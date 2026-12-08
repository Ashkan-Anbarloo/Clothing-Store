"""
تست‌های مدل User و UserManager
"""
import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from accounts.models import User


@pytest.mark.django_db
class TestUserModel:
    """تست‌های مدل User"""

    def test_create_user_success(self):
        """ساخت کاربر معتبر"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.phone == "09123456789"
        assert user.first_name == "علی"
        assert user.last_name == "محمدی"
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
        assert not user.has_usable_password()

    def test_create_user_with_password(self):
        """ساخت کاربر با رمز عبور"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
            password="testpass123",
        )
        assert user.has_usable_password()
        assert user.check_password("testpass123")

    def test_create_superuser(self):
        """ساخت سوپریوزر"""
        user = User.objects.create_superuser(
            phone="09123456789",
            first_name="ادمین",
            last_name="سیستم",
            password="admin123",
        )
        assert user.is_staff is True
        assert user.is_superuser is True
        assert user.has_usable_password()

    def test_phone_normalization_on_save(self):
        """نرمال‌سازی شماره موبایل هنگام ذخیره"""
        user = User.objects.create_user(
            phone="+989123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.phone == "09123456789"

    def test_phone_normalization_persian_digits(self):
        """نرمال‌سازی اعداد فارسی"""
        user = User.objects.create_user(
            phone="۰۹۱۲۳۴۵۶۷۸۹",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.phone == "09123456789"

    def test_unique_phone_constraint(self):
        """شماره موبایل باید یونیک باشه"""
        User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
        )
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                phone="09123456789",
                first_name="رضا",
                last_name="احمدی",
            )

    def test_invalid_phone_format(self):
        """شماره موبایل نامعتبر"""
        user = User(
            phone="12345",
            first_name="علی",
            last_name="محمدی",
        )
        with pytest.raises(ValidationError):
            user.full_clean()

    def test_phone_must_start_with_09(self):
        """شماره موبایل باید با 09 شروع بشه"""
        user = User(
            phone="08123456789",
            first_name="علی",
            last_name="محمدی",
        )
        with pytest.raises(ValidationError):
            user.full_clean()

    def test_get_full_name(self):
        """تست متد get_full_name"""
        user = User(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.get_full_name() == "علی محمدی"

    def test_get_short_name(self):
        """تست متد get_short_name"""
        user = User(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.get_short_name() == "علی"

    def test_str_representation(self):
        """تست __str__"""
        user = User(phone="09123456789")
        assert str(user) == "09123456789"

    def test_username_field(self):
        """تست USERNAME_FIELD"""
        assert User.USERNAME_FIELD == "phone"

    def test_required_fields(self):
        """تست REQUIRED_FIELDS"""
        assert "first_name" in User.REQUIRED_FIELDS
        assert "last_name" in User.REQUIRED_FIELDS


@pytest.mark.django_db
class TestUserManager:
    """تست‌های UserManager"""

    def test_create_user_without_phone(self):
        """ساخت کاربر بدون شماره موبایل"""
        with pytest.raises(ValueError, match="شماره موبایل الزامی است"):
            User.objects.create_user(phone="", first_name="علی", last_name="محمدی")

    def test_create_user_normalizes_phone(self):
        """UserManager شماره رو نرمال می‌کنه"""
        user = User.objects.create_user(
            phone="+989123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.phone == "09123456789"

    def test_create_user_defaults(self):
        """تست مقادیر پیش‌فرض create_user"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
        )
        assert user.is_staff is False
        assert user.is_superuser is False

    def test_create_superuser_defaults(self):
        """تست مقادیر پیش‌فرض create_superuser"""
        user = User.objects.create_superuser(
            phone="09123456789",
            first_name="ادمین",
            last_name="سیستم",
        )
        assert user.is_staff is True
        assert user.is_superuser is True
