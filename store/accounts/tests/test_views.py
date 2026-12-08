"""
تست‌های Integration برای API Views
"""
import pytest
from django.conf import settings
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User


@pytest.mark.django_db
class TestSendOTPView:
    """تست SendOTPView"""

    def test_send_otp_success(self, api_client, user_data, mock_sms):
        """ارسال موفق OTP"""
        url = reverse("accounts:send-otp")
        response = api_client.post(url, {"phone": user_data["phone"]})

        assert response.status_code == status.HTTP_200_OK
        assert "کد ارسال شد" in response.data["detail"]
        assert len(mock_sms) == 1

    def test_send_otp_to_inactive_user(self, api_client, inactive_user):
        """ارسال OTP به کاربر غیرفعال"""
        url = reverse("accounts:send-otp")
        response = api_client.post(url, {"phone": inactive_user.phone})

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_send_otp_cooldown(self, api_client, user_data, mock_sms):
        """محدودیت cooldown"""
        url = reverse("accounts:send-otp")
        api_client.post(url, {"phone": user_data["phone"]})

        # تلاش دوباره
        response = api_client.post(url, {"phone": user_data["phone"]})
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    def test_send_otp_invalid_phone(self, api_client):
        """شماره نامعتبر"""
        url = reverse("accounts:send-otp")
        response = api_client.post(url, {"phone": "invalid"})

        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestVerifyOTPView:
    """تست VerifyOTPView"""

    def test_verify_existing_user(self, api_client, user, otp_code):
        """تأیید کاربر موجود"""
        url = reverse("accounts:verify-otp")
        response = api_client.post(
            url,
            {
                "phone": user.phone,
                "code": otp_code,
            },
        )

        assert response.status_code == status.HTTP_200_OK
        assert "user" in response.data
        assert response.data["user"]["phone"] == user.phone
        assert settings.AUTH_COOKIE_ACCESS_NAME in response.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in response.cookies

    def test_verify_new_user(self, api_client, user_data, otp_code):
        """تأیید و ایجاد کاربر جدید"""
        url = reverse("accounts:verify-otp")
        response = api_client.post(
            url,
            {
                "phone": user_data["phone"],
                "code": otp_code,
                "first_name": "علی",
                "last_name": "محمدی",
            },
        )

        assert response.status_code == status.HTTP_200_OK
        assert "user" in response.data
        assert User.objects.filter(phone=user_data["phone"]).exists()

    def test_verify_wrong_code(self, api_client, user, otp_code):
        """کد اشتباه"""
        url = reverse("accounts:verify-otp")
        response = api_client.post(
            url,
            {
                "phone": user.phone,
                "code": "999999",
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_verify_inactive_user(self, api_client, inactive_user, otp_code):
        """تأیید کاربر غیرفعال"""
        cache.set(f"otp:code:{inactive_user.phone}", otp_code, 300)
        url = reverse("accounts:verify-otp")
        response = api_client.post(
            url,
            {
                "phone": inactive_user.phone,
                "code": otp_code,
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestTokenRefreshView:
    """تست TokenRefreshView"""

    def test_refresh_from_cookie(self, api_client, user):
        """refresh از کوکی"""
        refresh = RefreshToken.for_user(user)
        api_client.cookies[settings.AUTH_COOKIE_REFRESH_NAME] = str(refresh)

        url = reverse("accounts:token-refresh")
        response = api_client.post(url)

        assert response.status_code == status.HTTP_200_OK
        assert settings.AUTH_COOKIE_ACCESS_NAME in response.cookies

    def test_refresh_from_body(self, api_client, user):
        """refresh از body"""
        refresh = RefreshToken.for_user(user)

        url = reverse("accounts:token-refresh")
        response = api_client.post(url, {"refresh": str(refresh)})

        assert response.status_code == status.HTTP_200_OK

    def test_refresh_no_token(self, api_client):
        """بدون توکن"""
        url = reverse("accounts:token-refresh")
        response = api_client.post(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestLogoutView:
    """تست LogoutView"""

    def test_logout_success(self, user):
        """خروج موفق"""
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken

        client = APIClient()
        refresh = RefreshToken.for_user(user)
        url = reverse("accounts:logout")
        
        response = client.post(url, {"refresh": str(refresh)})
        assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.django_db
class TestMeView:
    """تست MeView"""

    def test_get_user_info(self, authenticated_client, user):
        """دریافت اطلاعات کاربر"""
        url = reverse("accounts:me")
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["phone"] == user.phone

    def test_update_user_info(self, authenticated_client, user):
        """آپدیت اطلاعات کاربر"""
        url = reverse("accounts:me")
        response = authenticated_client.patch(
            url,
            {
                "first_name": "رضا",
                "last_name": "احمدی",
            },
        )

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.first_name == "رضا"
        assert user.last_name == "احمدی"

    def test_me_unauthenticated(self, api_client):
        """دسترسی بدون احراز هویت"""
        url = reverse("accounts:me")
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestAuthFlowIntegration:
    """تست جریان کامل احراز هویت"""

    def test_complete_auth_flow(self, api_client, user_data, mock_sms):
        """جریان کامل: ارسال → تأیید → دسترسی به API"""
        # 1. ارسال OTP
        send_url = reverse("accounts:send-otp")
        api_client.post(send_url, {"phone": user_data["phone"]})

        otp_code = cache.get(f"otp:code:{user_data['phone']}")

        # 2. تأیید OTP
        verify_url = reverse("accounts:verify-otp")
        response = api_client.post(
            verify_url,
            {
                "phone": user_data["phone"],
                "code": otp_code,
                "first_name": "علی",
                "last_name": "محمدی",
            },
        )
        assert response.status_code == status.HTTP_200_OK

        # 3. دسترسی به API محافظت‌شده
        me_url = reverse("accounts:me")
        response = api_client.get(me_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["first_name"] == "علی"


