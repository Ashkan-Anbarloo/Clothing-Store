import pytest

from orders.serializers import (
    CreateOrderItemSerializer,
    CreateOrderSerializer,
    OrderDetailSerializer,
    OrderListSerializer,
)


@pytest.mark.parametrize(
    "phone, expected",
    [
        ("09123456789", "09123456789"),
        ("۰۹۱۲۳۴۵۶۷۸۹", "09123456789"),
        ("٠٩١٢٣٤٥٦٧٨٩", "09123456789"),
        ("+989123456789", "09123456789"),
    ],
)
def test_create_order_serializer_normalizes_phone(phone, expected):
    serializer = CreateOrderSerializer(data={
        "items": [{"variant_id": 1, "quantity": 2}],
        "recipient_name": "Test",
        "recipient_phone": phone,
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "۱۲۳۴۵۶۷۸۹۰",
    })
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["recipient_phone"] == expected
    assert serializer.validated_data["postal_code"] == "1234567890"


@pytest.mark.parametrize("phone", ["123", "091234", "+12345678901", "abcdefghijk"])
def test_create_order_serializer_rejects_invalid_phone(phone):
    serializer = CreateOrderSerializer(data={
        "items": [{"variant_id": 1, "quantity": 1}],
        "recipient_name": "Test",
        "recipient_phone": phone,
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    })
    assert not serializer.is_valid()
    assert "recipient_phone" in serializer.errors


@pytest.mark.parametrize("postal_code", ["123", "12345678901", "abcdefghij"])
def test_create_order_serializer_rejects_invalid_postal_code(postal_code):
    serializer = CreateOrderSerializer(data={
        "items": [{"variant_id": 1, "quantity": 1}],
        "recipient_name": "Test",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": postal_code,
    })
    assert not serializer.is_valid()
    assert "postal_code" in serializer.errors


def test_create_order_serializer_requires_non_empty_items():
    serializer = CreateOrderSerializer(data={
        "items": [],
        "recipient_name": "Test",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    })
    assert not serializer.is_valid()
    assert "items" in serializer.errors


@pytest.mark.parametrize("quantity", [0, -1, 11])
def test_create_order_item_serializer_rejects_invalid_quantity(quantity):
    serializer = CreateOrderItemSerializer(data={
        "variant_id": 1,
        "quantity": quantity,
    })
    assert not serializer.is_valid()
    assert "quantity" in serializer.errors


def test_create_order_serializer_rejects_more_than_50_items():
    serializer = CreateOrderSerializer(data={
        "items": [{"variant_id": i + 1, "quantity": 1} for i in range(51)],
        "recipient_name": "Test",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    })
    assert not serializer.is_valid()
    assert "items" in serializer.errors


def test_get_items_and_shipping_returns_service_input_format():
    serializer = CreateOrderSerializer(data={
        "items": [
            {"variant_id": 12, "quantity": 2},
            {"variant_id": 13, "quantity": 1},
        ],
        "recipient_name": "Test",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    })
    assert serializer.is_valid(), serializer.errors

    items, shipping = serializer.get_items_and_shipping()

    assert items == [(12, 2), (13, 1)]
    assert shipping == {
        "recipient_name": "Test",
        "recipient_phone": "09123456789",
        "province": "استان",
        "city": "شهر",
        "address": "آدرس",
        "postal_code": "1234567890",
    }


@pytest.mark.django_db
def test_order_list_serializer_counts_total_quantity(order):
    serializer = OrderListSerializer(order)
    assert serializer.data["items_count"] == sum(
        item.quantity for item in order.items.all()
    )


@pytest.mark.django_db
def test_order_detail_serializer_contains_nested_items(order):
    data = OrderDetailSerializer(order).data
    assert len(data["items"]) == order.items.count()
    assert data["items"][0]["line_total"] == (
        data["items"][0]["unit_price"] * data["items"][0]["quantity"]
    )
