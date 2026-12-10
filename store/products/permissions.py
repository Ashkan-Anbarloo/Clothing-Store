from rest_framework.permissions import BasePermission


class IsReviewOwner(BasePermission):
    """فقط صاحب کامنت می‌تواند آن را ویرایش یا حذف کند."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id

