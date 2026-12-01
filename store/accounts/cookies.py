from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication


def set_auth_cookies(response, access, refresh):
    """توکن‌ها را در کوکی HttpOnly قرار می‌دهد."""
    access_max_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    refresh_max_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())

    response.set_cookie(
        settings.AUTH_COOKIE_ACCESS_NAME,
        access,
        max_age=access_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/",
    )
    # کوکی refresh فقط به مسیرهای accounts فرستاده می‌شود
    response.set_cookie(
        settings.AUTH_COOKIE_REFRESH_NAME,
        refresh,
        max_age=refresh_max_age,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/api/accounts/",
    )


def clear_auth_cookies(response):
    """هنگام خروج، کوکی‌ها را پاک می‌کند."""
    response.delete_cookie(settings.AUTH_COOKIE_ACCESS_NAME, path="/")
    response.delete_cookie(settings.AUTH_COOKIE_REFRESH_NAME, path="/api/accounts/")


class CookieJWTAuthentication(JWTAuthentication):
    """اگر هدر Authorization نبود، توکن را از کوکی access می‌خواند."""

    def authenticate(self, request):
        if self.get_header(request) is not None:
            return super().authenticate(request)

        raw_token = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS_NAME)
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token
