from rest_framework.permissions import BasePermission


class IsVerifiedUser(BasePermission):
    """فقط کاربر لاگین‌شده، فعال و دارای نام کامل."""

    message = "برای انجام این کار باید با شماره موبایل خود وارد شوید."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.first_name
            and user.last_name
        )
