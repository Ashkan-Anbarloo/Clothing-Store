"""
Integration tests exercise multiple layers together:
DRF endpoint -> serializer -> order service -> ORM/models -> inventory.
"""

import pytest
from rest_framework import status

from orders.models import Order


BASE_URL = "/api/orders/"


@pytest.mark.django_db
def test_full_checkout_list_detail_and_cancel_flow(
    authenticated_client, user, variant
):
    initial_stock = variant.stock
    payload = {
        "items": [
            {"variant_id": variant.pk, "quantity": 1},
            {"variant_id": variant.pk, "quantity": 2},
        ],
        "recipient_name": "مشتری یکپارچه",
        "recipient_phone": "۰۹۱۲۳۴۵۶۷۸۹",
        "province": "خراسان شمالی",
        "city": "بجنورد",
        "address": "آدرس یکپارچه",
        "postal_code": "۱۲۳۴۵۶۷۸۹۰",
    }

    # Create: request validation + serializer + service + stock reservation.
    create_response = authenticated_client.post(
        BASE_URL, payload, format="json"
    )
    assert create_response.status_code == status.HTTP_201_CREATED

    order_id = create_response.data["id"]
    order = Order.objects.get(pk=order_id)
    variant.refresh_from_db()

    assert order.user == user
    assert order.status == Order.Status.PENDING
    assert order.items.count() == 1
    assert order.items.get().quantity == 3
    assert variant.stock == initial_stock - 3
    assert order.total_price == variant.product.final_price * 3

    # List and retrieve: user-scoped querysets + response serializers.
    list_response = authenticated_client.get(BASE_URL)
    assert list_response.status_code == status.HTTP_200_OK
    assert any(row["id"] == order_id for row in list_response.data)

    detail_response = authenticated_client.get(f"{BASE_URL}{order_id}/")
    assert detail_response.status_code == status.HTTP_200_OK
    assert detail_response.data["items"][0]["line_total"] == (
        variant.product.final_price * 3
    )

    # Cancel: view -> service -> stock restoration + status update.
    cancel_response = authenticated_client.post(
        f"{BASE_URL}{order_id}/cancel/"
    )
    assert cancel_response.status_code == status.HTTP_200_OK

    order.refresh_from_db()
    variant.refresh_from_db()
    assert order.status == Order.Status.CANCELLED
    assert variant.stock == initial_stock


@pytest.mark.django_db
def test_checkout_is_atomic_when_one_of_multiple_variants_has_no_stock(
    authenticated_client, variant, second_variant
):
    first_initial_stock = variant.stock
    second_variant.stock = 0
    second_variant.save(update_fields=["stock"])

    payload = {
        "items": [
            {"variant_id": variant.pk, "quantity": 2},
            {"variant_id": second_variant.pk, "quantity": 1},
        ],
        "recipient_name": "مشتری تست",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    }

    response = authenticated_client.post(BASE_URL, payload, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    variant.refresh_from_db()
    second_variant.refresh_from_db()

    # The first stock update must roll back when the second item fails.
    assert variant.stock == first_initial_stock
    assert second_variant.stock == 0
    assert not Order.objects.exists()


@pytest.mark.django_db
def test_user_cannot_retrieve_or_cancel_another_users_order(
    authenticated_client, another_user, variant, shipping_data
):
    from datetime import timedelta
    from django.utils import timezone

    other_order = Order.objects.create(
        user=another_user,
        expires_at=timezone.now() + timedelta(minutes=30),
        **shipping_data,
    )

    detail = authenticated_client.get(f"{BASE_URL}{other_order.pk}/")
    cancel = authenticated_client.post(
        f"{BASE_URL}{other_order.pk}/cancel/"
    )

    assert detail.status_code == status.HTTP_404_NOT_FOUND
    assert cancel.status_code == status.HTTP_404_NOT_FOUND
