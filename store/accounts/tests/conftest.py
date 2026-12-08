"""
Pytest fixtures مشترک برای تست‌های accounts
"""
import pytest
from django.conf import settings
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User


@pytest.fixture
def api_client():
    """کلاینت API برای تست‌های view"""
    return APIClient()


@pytest.fixture
def user_data():
    """داده‌های نمونه برای ساخت کاربر"""
    return {
        "phone": "09123456789",
        "first_name": "علی",
        "last_name": "محمدی",
    }


@pytest.fixture
def user(db, user_data):
    """کاربر نمونه در دیتابیس"""
    return User.objects.create_user(**user_data)


@pytest.fixture
def another_user(db):
    """کاربر دوم برای تست‌های چندکاربره"""
    return User.objects.create_user(
        phone="09133334444",
        first_name="رضا",
        last_name="احمدی",
    )


@pytest.fixture
def inactive_user(db):
    """کاربر غیرفعال"""
    return User.objects.create_user(
        phone="09111112222",
        first_name="سارا",
        last_name="کریمی",
        is_active=False,
    )


@pytest.fixture
def superuser(db):
    """ادمین"""
    return User.objects.create_superuser(
        phone="09199998888",
        first_name="ادمین",
        last_name="سیستم",
        password="admin123",
    )


@pytest.fixture
def authenticated_client(api_client, user):
    """کلاینت احراز هویت شده با JWT"""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return api_client


@pytest.fixture
def otp_code(user_data):
    """کد OTP نمونه در کش"""
    phone = user_data["phone"]
    code = "123456"
    cache.set(f"otp:code:{phone}", code, settings.OTP_EXPIRE_SECONDS)
    return code


@pytest.fixture(autouse=True)
def clear_cache():
    """پاک کردن کش قبل از هر تست"""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def mock_sms(monkeypatch):
    """Mock کردن ارسال SMS"""
    sent_messages = []

    def fake_send_sms(phone, message):
        sent_messages.append({"phone": phone, "message": message})

    monkeypatch.setattr("accounts.otp.send_sms", fake_send_sms)
    return sent_messages
