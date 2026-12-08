"""
تست‌های Serializers
"""
import pytest
from django.conf import settings
from django.core.cache import cache
from rest_framework.exceptions import ValidationError

from accounts.models import User
from accounts.serializers import (
    CookieTokenRefreshSerializer,
    LogoutSerializer,
    SendOTPSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)


@pytest.mark.django_db
class TestSendOTPSerializer:
    """تست SendOTPSerializer"""

    def test_valid_phone(self):
        """شماره معتبر"""
        s = SendOTPSerializer(data={"phone": "09123456789"})
        assert s.is_valid()
        assert s.validated_data["phone"] == "09123456789"

    def test_phone_normalization(self):
        """نرمال‌سازی شماره"""
        s = SendOTPSerializer(data={"phone": "+989123456789"})
        assert s.is_valid()
        assert s.validated_data["phone"] == "09123456789"

    def test_invalid_phone_format(self):
        """فرمت نامعتبر"""
        s = SendOTPSerializer(data={"phone": "12345"})
        assert not s.is_valid()
        assert "phone" in s.errors

    def test_inactive_user_blocked(self, inactive_user):
        """کاربر غیرفعال نمی‌تونه کد بگیره"""
        s = SendOTPSerializer(data={"phone": inactive_user.phone})
        assert not s.is_valid()
        assert "phone" in s.errors
        assert "غیرفعال" in str(s.errors["phone"])

    def test_active_user_allowed(self, user):
        """کاربر فعال می‌تونه کد بگیره"""
        s = SendOTPSerializer(data={"phone": user.phone})
        assert s.is_valid()


@pytest.mark.django_db
class TestVerifyOTPSerializer:
    """تست VerifyOTPSerializer"""

    def test_valid_data_existing_user(self, user, otp_code):
        """تأیید کاربر موجود"""
        s = VerifyOTPSerializer(
            data={
                "phone": user.phone,
                "code": otp_code,
            }
        )
        assert s.is_valid()
        assert s.validated_data["user"] == user
        assert s.validated_data["phone"] == user.phone

    def test_valid_data_new_user(self, user_data, otp_code):
        """تأیید کاربر جدید با نام و نام‌خانوادگی"""
        phone = user_data["phone"]
        s = VerifyOTPSerializer(
            data={
                "phone": phone,
                "code": otp_code,
                "first_name": "علی",
                "last_name": "محمدی",
            }
        )
        assert s.is_valid()
        assert s.validated_data["user"] is None
        assert s.validated_data["first_name"] == "علی"
        assert s.validated_data["last_name"] == "محمدی"

    def test_new_user_missing_first_name(self, user_data, otp_code):
        """کاربر جدید بدون نام"""
        phone = user_data["phone"]
        s = VerifyOTPSerializer(
            data={
                "phone": phone,
                "code": otp_code,
                "last_name": "محمدی",
            }
        )
        assert not s.is_valid()
        assert "first_name" in s.errors

    def test_new_user_missing_last_name(self, user_data, otp_code):
        """کاربر جدید بدون نام‌خانوادگی"""
        phone = user_data["phone"]
        s = VerifyOTPSerializer(
            data={
                "phone": phone,
                "code": otp_code,
                "first_name": "علی",
            }
        )
        assert not s.is_valid()
        assert "last_name" in s.errors

    def test_new_user_empty_first_name(self, user_data, otp_code):
        """کاربر جدید با نام خالی"""
        phone = user_data["phone"]
        s = VerifyOTPSerializer(
            data={
                "phone": phone,
                "code": otp_code,
                "first_name": "   ",
                "last_name": "محمدی",
            }
        )
        assert not s.is_valid()
        assert "first_name" in s.errors

    def test_existing_user_no_name_required(self, user, otp_code):
        """کاربر موجود نیازی به نام نداره"""
        s = VerifyOTPSerializer(
            data={
                "phone": user.phone,
                "code": otp_code,
            }
        )
        assert s.is_valid()

    def test_invalid_code_format_short(self, user_data):
        """کد کوتاه‌تر از حد مجاز"""
        s = VerifyOTPSerializer(
            data={
                "phone": user_data["phone"],
                "code": "123",
            }
        )
        assert not s.is_valid()
        assert "code" in s.errors

    def test_invalid_code_format_long(self, user_data):
        """کد بلندتر از حد مجاز"""
        s = VerifyOTPSerializer(
            data={
                "phone": user_data["phone"],
                "code": "1234567890",
            }
        )
        assert not s.is_valid()
        assert "code" in s.errors

    def test_invalid_code_non_digit(self, user_data):
        """کد با کاراکتر غیرعددی"""
        s = VerifyOTPSerializer(
            data={
                "phone": user_data["phone"],
                "code": "12a456",
            }
        )
        assert not s.is_valid()
        assert "code" in s.errors

    def test_wrong_code_validation(self, user_data, otp_code):
        """کد اشتباه"""
        phone = user_data["phone"]
        s = VerifyOTPSerializer(
            data={
                "phone": phone,
                "code": "999999",
                "first_name": "علی",
                "last_name": "محمدی",
            }
        )
        assert not s.is_valid()
        assert "code" in s.errors

    def test_inactive_user_blocked(self, inactive_user, otp_code):
        """کاربر غیرفعال نمی‌تونه وارد بشه"""
        cache.set(f"otp:code:{inactive_user.phone}", otp_code, 300)
        s = VerifyOTPSerializer(
            data={
                "phone": inactive_user.phone,
                "code": otp_code,
            }
        )
        assert not s.is_valid()
        assert "phone" in s.errors

    def test_phone_normalization(self, user, otp_code):
        """نرمال‌سازی شماره در serializer"""
        cache.set(f"otp:code:{user.phone}", otp_code, 300)
        s = VerifyOTPSerializer(
            data={
                "phone": "+98" + user.phone[1:],
                "code": otp_code,
            }
        )
        assert s.is_valid()
        assert s.validated_data["phone"] == user.phone


@pytest.mark.django_db
class TestUserSerializer:
    """تست UserSerializer"""

    def test_serialize_user(self, user):
        """سریالایز کاربر"""
        s = UserSerializer(user)
        data = s.data

        assert data["id"] == user.id
        assert data["phone"] == user.phone
        assert data["first_name"] == user.first_name
        assert data["last_name"] == user.last_name

    def test_update_user(self, user):
        """آپدیت کاربر"""
        s = UserSerializer(
            user,
            data={
                "first_name": "رضا",
                "last_name": "احمدی",
            },
            partial=True,
        )
        assert s.is_valid()
        updated = s.save()

        assert updated.first_name == "رضا"
        assert updated.last_name == "احمدی"
        assert updated.phone == user.phone  # phone تغییر نکرده

    def test_phone_readonly(self, user):
        """phone فیلد readonly است"""
        s = UserSerializer(
            user,
            data={
                "phone": "09111111111",
                "first_name": "رضا",
            },
            partial=True,
        )
        assert s.is_valid()
        updated = s.save()

        # phone نباید تغییر کرده باشه
        assert updated.phone == user.phone

    def test_id_readonly(self, user):
        """id فیلد readonly است"""
        original_id = user.id
        s = UserSerializer(
            user,
            data={
                "id": 999,
                "first_name": "رضا",
            },
            partial=True,
        )
        assert s.is_valid()
        updated = s.save()

        assert updated.id == original_id


class TestCookieTokenRefreshSerializer:
    """تست CookieTokenRefreshSerializer"""

    def test_refresh_from_body(self, user, rf):
        """refresh از بدنه"""
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        request = rf.post("/")

        s = CookieTokenRefreshSerializer(
            data={"refresh": str(refresh)}, context={"request": request}
        )
        assert s.is_valid()
        assert "access" in s.validated_data

    def test_refresh_from_cookie(self, user, rf):
        """refresh از کوکی"""
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        request = rf.post("/")
        request.COOKIES = {settings.AUTH_COOKIE_REFRESH_NAME: str(refresh)}

        s = CookieTokenRefreshSerializer(data={}, context={"request": request})
        assert s.is_valid()
        assert "access" in s.validated_data

    def test_no_refresh_token(self, rf):
        """بدون refresh token باید exception بده"""
        from rest_framework_simplejwt.exceptions import InvalidToken
        
        request = rf.post("/")
        s = CookieTokenRefreshSerializer(data={}, context={"request": request})
        
        # serializer باید exception بده چون توکن نیست
        with pytest.raises(InvalidToken):
            s.is_valid(raise_exception=True)


class TestLogoutSerializer:
    """تست LogoutSerializer"""

    def test_logout_with_valid_token(self, user):
        """خروج با توکن معتبر"""
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = RefreshToken.for_user(user)
        s = LogoutSerializer(data={"refresh": str(refresh)})
        assert s.is_valid()
        s.save()  # باید بدون خطا اجرا بشه

    def test_logout_with_invalid_token(self):
        """خروج با توکن نامعتبر"""
        s = LogoutSerializer(data={"refresh": "invalid-token"})
        assert s.is_valid()  # validation نمی‌کنه
        s.save()  # باید بدون خطا اجرا بشه (silent fail)

    def test_logout_without_token(self):
        """خروج بدون توکن"""
        s = LogoutSerializer(data={})
        assert s.is_valid()
        s.save()  # باید بدون خطا اجرا بشه
