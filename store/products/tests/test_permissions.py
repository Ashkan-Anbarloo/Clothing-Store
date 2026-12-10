import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from products.models import Review
from products.permissions import IsReviewOwner
from accounts.permissions import IsVerifiedUser


@pytest.mark.django_db
def test_review_owner_can_access_own_review(user, product):
    review = Review.objects.create(product=product, user=user, rating=5)

    # Permissionها باید Request متعلق به DRF دریافت کنند، نه WSGIRequest خام.
    request = Request(APIRequestFactory().get("/"))
    request.user = user

    assert IsReviewOwner().has_object_permission(request, None, review) is True


@pytest.mark.django_db
def test_other_user_cannot_access_review(other_user, user, product):
    review = Review.objects.create(product=product, user=user, rating=5)

    request = Request(APIRequestFactory().get("/"))
    request.user = other_user

    assert IsReviewOwner().has_object_permission(request, None, review) is False


@pytest.mark.django_db
def test_verified_user_permission_accepts_active_complete_user(user):
    request = Request(APIRequestFactory().post("/"))
    request.user = user

    assert IsVerifiedUser().has_permission(request, None) is True


@pytest.mark.django_db
def test_verified_user_permission_rejects_anonymous_user():
    request = Request(APIRequestFactory().post("/"))
    request.user = AnonymousUser()

    assert IsVerifiedUser().has_permission(request, None) is False


@pytest.mark.django_db
@pytest.mark.parametrize(
    "field,value",
    [
        ("is_active", False),
        ("first_name", ""),
        ("last_name", ""),
    ],
)
def test_verified_user_permission_rejects_incomplete_or_inactive_user(
    user, field, value
):
    setattr(user, field, value)
    user.save()

    request = Request(APIRequestFactory().post("/"))
    request.user = user

    assert IsVerifiedUser().has_permission(request, None) is False
