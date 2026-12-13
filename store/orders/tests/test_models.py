from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from orders.models import Order, OrderItem


@pytest.mark.django_db
class TestOrderModel:
    def test_default_status_is_pending(self, user, shipping_data):
        order = Order.objects.create(
            user=user,
            expires_at=timezone.now() + timedelta(minutes=30),
            **shipping_data,
        )
        assert order.status == Order.Status.PENDING

    def test_str_uses_order_number_or_primary_key(self, order):
        assert str(order) == f"سفارش {order.pk}"
        order.order_number = "100123"
        assert str(order) == "سفارش 100123"

    def test_order_item_line_total(self, order):
        item = order.items.get()
        assert item.line_total == item.unit_price * item.quantity

    def test_order_item_string_representation(self, order):
        item = order.items.get()
        assert str(item) == f"{item.product_name} × {item.quantity}"

    def test_same_variant_cannot_be_added_twice_to_one_order(
        self, order, variant
    ):
        item = order.items.get()
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.create(
                    order=order,
                    variant=variant,
                    product_name=item.product_name,
                    color_name=item.color_name,
                    size_name=item.size_name,
                    sku=item.sku,
                    original_price=item.original_price,
                    discount_percent=item.discount_percent,
                    unit_price=item.unit_price,
                    quantity=1,
                )

    def test_order_item_quantity_must_be_at_least_one(
        self, order, second_variant
    ):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.create(
                    order=order,
                    variant=second_variant,
                    product_name="نام",
                    color_name="رنگ",
                    size_name="سایز",
                    sku=second_variant.sku,
                    original_price=100,
                    discount_percent=0,
                    unit_price=100,
                    quantity=0,
                )

    def test_order_item_discount_cannot_exceed_100(
        self, order, second_variant
    ):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                OrderItem.objects.create(
                    order=order,
                    variant=second_variant,
                    product_name="نام",
                    color_name="رنگ",
                    size_name="سایز",
                    sku=second_variant.sku,
                    original_price=100,
                    discount_percent=101,
                    unit_price=100,
                    quantity=1,
                )
