from django.conf import settings
from django.db import IntegrityError, transaction
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .cookies import clear_auth_cookies, set_auth_cookies
from .models import User
from .otp import OTPError, SMSSendError, send_otp
from .serializers import (
    CookieTokenRefreshSerializer,
    LogoutSerializer,
    SendOTPSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)
from .throttles import OTPSendThrottle, OTPVerifyThrottle


class SendOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [OTPSendThrottle]

    def post(self, request):
        s = SendOTPSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        phone = s.validated_data["phone"]

        try:
            send_otp(phone)
        except SMSSendError as e:
            return Response({"detail": str(e)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except OTPError as e:
            return Response({"detail": str(e)}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        return Response({
            "detail": "کد ارسال شد.",
            "is_new_user": not User.objects.filter(phone=phone).exists(),
            "expires_in": settings.OTP_EXPIRE_SECONDS,
        })


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [OTPVerifyThrottle]

    def post(self, request):
        s = VerifyOTPSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data

        user = data["user"]
        created = user is None
        if created:
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        phone=data["phone"],
                        first_name=data["first_name"].strip(),
                        last_name=data["last_name"].strip(),
                    )
            except IntegrityError:
                # درخواست هم‌زمان دیگری کاربر را ساخته است
                user = User.objects.get(phone=data["phone"])
                created = False

        refresh = RefreshToken.for_user(user)
        response = Response({
            "user": UserSerializer(user).data,
            "created": created,
        })
        set_auth_cookies(response, str(refresh.access_token), str(refresh))
        return response


class CookieTokenRefreshView(TokenRefreshView):
    """refresh را از کوکی می‌خواند و کوکی‌های جدید را ست می‌کند."""

    authentication_classes = []
    serializer_class = CookieTokenRefreshSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0])

        tokens = serializer.validated_data
        response = Response({"detail": "توکن تمدید شد."})
        set_auth_cookies(
            response,
            tokens["access"],
            tokens.get("refresh") or request.COOKIES.get(settings.AUTH_COOKIE_REFRESH_NAME),
        )
        return response


class LogoutView(APIView):
    # بدون احراز هویت: حتی اگر access منقضی شده باشد، کاربر می‌تواند خارج شود
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh = request.data.get("refresh") or request.COOKIES.get(
            settings.AUTH_COOKIE_REFRESH_NAME
        )
        serializer = LogoutSerializer(data={"refresh": refresh})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        response = Response(status=status.HTTP_204_NO_CONTENT)
        clear_auth_cookies(response)
        return response


class MeView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user
