import pytest
from rest_framework import status

from orders.models import Order


BASE_URL = "/api/orders/"


def valid_payload(variant_id):
    return {
        "items": [{"variant_id": variant_id, "quantity": 2}],
        "recipient_name": "گیرنده تست",
        "recipient_phone": "۰۹۱۲۳۴۵۶۷۸۹",
        "province": "خراسان شمالی",
        "city": "بجنورد",
        "address": "خیابان نمونه",
        "postal_code": "۱۲۳۴۵۶۷۸۹۰",
    }


@pytest.mark.django_db
def test_order_list_requires_authentication(api_client):
    response = api_client.get(BASE_URL)
    # بسته به تنظیمات authentication در پروژه، پاسخ می‌تواند 401 یا 403 باشد.
    assert response.status_code in (
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    )


@pytest.mark.django_db
def test_order_list_requires_verified_active_user(api_client, inactive_user):
    api_client.force_authenticate(user=inactive_user)
    response = api_client.get(BASE_URL)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_order_list_requires_first_and_last_name(api_client, incomplete_user):
    api_client.force_authenticate(user=incomplete_user)
    response = api_client.get(BASE_URL)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_order_list_returns_only_current_users_orders(
    authenticated_client, order, another_user, shipping_data
):
    from datetime import timedelta
    from django.utils import timezone

    Order.objects.create(
        user=another_user,
        expires_at=timezone.now() + timedelta(minutes=30),
        **shipping_data,
    )

    response = authenticated_client.get(BASE_URL)
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]["id"] == order.pk


@pytest.mark.django_db
def test_create_order_endpoint_creates_order_and_decreases_stock(
    authenticated_client, variant
):
    initial_stock = variant.stock
    response = authenticated_client.post(
        BASE_URL, valid_payload(variant.pk), format="json"
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["status"] == Order.Status.PENDING
    assert response.data["items"][0]["quantity"] == 2

    variant.refresh_from_db()
    assert variant.stock == initial_stock - 2
    assert Order.objects.filter(order_number=str(100000 + response.data["id"])).exists()


@pytest.mark.django_db
def test_create_order_endpoint_returns_validation_error(
    authenticated_client, variant
):
    payload = valid_payload(variant.pk)
    payload["recipient_phone"] = "invalid"
    response = authenticated_client.post(BASE_URL, payload, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "recipient_phone" in response.data



@pytest.mark.django_db
def test_create_order_endpoint_returns_service_error_for_insufficient_stock(
    authenticated_client, variant
):
    variant.stock = 5
    variant.save(update_fields=["stock"])

    payload = valid_payload(variant.pk)
    payload["items"][0]["quantity"] = 6

    response = authenticated_client.post(
        BASE_URL, payload, format="json"
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "detail" in response.data

    variant.refresh_from_db()
    assert variant.stock == 5
    assert not Order.objects.exists()



@pytest.mark.django_db
def test_order_detail_returns_own_order(authenticated_client, order):
    response = authenticated_client.get(f"{BASE_URL}{order.pk}/")
    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] == order.pk
    assert len(response.data["items"]) == 1


@pytest.mark.django_db
def test_order_detail_hides_other_users_order(
    authenticated_client, another_user, variant, shipping_data
):
    from datetime import timedelta
    from django.utils import timezone

    other_order = Order.objects.create(
        user=another_user,
        expires_at=timezone.now() + timedelta(minutes=30),
        **shipping_data,
    )
    response = authenticated_client.get(f"{BASE_URL}{other_order.pk}/")
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_cancel_endpoint_cancels_order_and_restores_stock(
    authenticated_client, order, variant
):
    # Simulate the stock reservation already made during order creation.
    variant.stock = 19
    variant.save(update_fields=["stock"])

    response = authenticated_client.post(f"{BASE_URL}{order.pk}/cancel/")

    assert response.status_code == status.HTTP_200_OK
    assert response.data["status"] == Order.Status.CANCELLED
    variant.refresh_from_db()
    assert variant.stock == 20


@pytest.mark.django_db
def test_cancel_endpoint_returns_404_for_other_users_order(
    authenticated_client, another_user, shipping_data
):
    from datetime import timedelta
    from django.utils import timezone

    other_order = Order.objects.create(
        user=another_user,
        expires_at=timezone.now() + timedelta(minutes=30),
        **shipping_data,
    )
    response = authenticated_client.post(f"{BASE_URL}{other_order.pk}/cancel/")
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_cancel_endpoint_returns_400_for_non_pending_order(
    authenticated_client, order
):
    order.status = Order.Status.PAID
    order.save(update_fields=["status"])

    response = authenticated_client.post(f"{BASE_URL}{order.pk}/cancel/")
    assert response.status_code == status.HTTP_400_BAD_REQUEST
