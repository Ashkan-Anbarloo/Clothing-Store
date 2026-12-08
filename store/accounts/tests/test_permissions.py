"""
تست‌های Permissions
"""
import pytest
from rest_framework.test import APIRequestFactory

from accounts.models import User
from accounts.permissions import IsVerifiedUser


@pytest.mark.django_db
class TestIsVerifiedUser:
    """تست IsVerifiedUser permission"""

    def setup_method(self):
        self.factory = APIRequestFactory()
        self.permission = IsVerifiedUser()

    def test_authenticated_active_user_with_full_name(self, user):
        """کاربر احراز شده، فعال و با نام کامل"""
        request = self.factory.get("/")
        request.user = user

        assert self.permission.has_permission(request, None) is True

    def test_authenticated_inactive_user(self, inactive_user):
        """کاربر غیرفعال"""
        request = self.factory.get("/")
        request.user = inactive_user

        assert self.permission.has_permission(request, None) is False

    def test_authenticated_user_without_first_name(self):
        """کاربر بدون نام"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="",
            last_name="محمدی",
        )
        request = self.factory.get("/")
        request.user = user

        assert self.permission.has_permission(request, None) is False

    def test_authenticated_user_without_last_name(self):
        """کاربر بدون نام‌خانوادگی"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="",
        )
        request = self.factory.get("/")
        request.user = user

        assert self.permission.has_permission(request, None) is False

    def test_unauthenticated_user(self):
        """کاربر احراز نشده"""
        from django.contrib.auth.models import AnonymousUser

        request = self.factory.get("/")
        request.user = AnonymousUser()

        assert self.permission.has_permission(request, None) is False

    def test_none_user(self):
        """user = None"""
        request = self.factory.get("/")
        request.user = None

        assert self.permission.has_permission(request, None) is False

    def test_permission_message(self):
        """بررسی پیام خطا"""
        assert "موبایل" in self.permission.message

    def test_superuser_allowed(self, superuser):
        """سوپریوزر مجاز است"""
        request = self.factory.get("/")
        request.user = superuser

        assert self.permission.has_permission(request, None) is True

    def test_staff_user_allowed(self):
        """کاربر staff مجاز است"""
        user = User.objects.create_user(
            phone="09123456789",
            first_name="علی",
            last_name="محمدی",
            is_staff=True,
        )
        request = self.factory.get("/")
        request.user = user

        assert self.permission.has_permission(request, None) is True
