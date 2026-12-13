from datetime import timedelta

import pytest
from django.utils import timezone

from orders.models import Order
from orders.services import (
    OrderError,
    admin_cancel_order,
    cancel_order,
    create_order,
    expire_order,
    expire_unpaid_orders,
    mark_as_paid,
)


@pytest.mark.django_db
def test_create_order_decreases_stock_and_calculates_discounted_total(
    user, variant, shipping_data
):
    initial_stock = variant.stock
    order = create_order(user, [(variant.pk, 2)], shipping_data)

    variant.refresh_from_db()
    item = order.items.get()

    assert variant.stock == initial_stock - 2
    assert item.original_price == variant.product.price
    assert item.discount_percent == variant.product.discount_percent
    assert item.unit_price == variant.product.final_price
    assert order.total_price == variant.product.final_price * 2
    assert order.order_number == str(100000 + order.pk)
    assert order.status == Order.Status.PENDING


@pytest.mark.django_db
def test_create_order_merges_duplicate_variant_ids(user, variant, shipping_data):
    order = create_order(
        user,
        [(variant.pk, 2), (variant.pk, 3)],
        shipping_data,
    )
    assert order.items.count() == 1
    assert order.items.get().quantity == 5
    variant.refresh_from_db()
    assert variant.stock == 15


@pytest.mark.django_db
@pytest.mark.parametrize("items", [[], [(1, 0)], [(1, -1)]])
def test_create_order_rejects_empty_or_non_positive_quantities(
    user, shipping_data, items
):
    with pytest.raises(OrderError):
        create_order(user, items, shipping_data)


@pytest.mark.django_db
def test_create_order_rejects_quantity_over_limit(user, variant, shipping_data):
    with pytest.raises(OrderError, match="حداکثر تعداد"):
        create_order(user, [(variant.pk, 11)], shipping_data)


@pytest.mark.django_db
def test_create_order_rejects_missing_variant(user, shipping_data):
    with pytest.raises(OrderError, match="پیدا نشد"):
        create_order(user, [(999999, 1)], shipping_data)



@pytest.mark.django_db
def test_create_order_rejects_insufficient_stock_and_rolls_back(
    user, variant, shipping_data
):
    # Set stock below the requested quantity,
    # while keeping requested quantity within the allowed limit.
    variant.stock = 5
    variant.save(update_fields=["stock"])

    initial_stock = variant.stock

    with pytest.raises(OrderError, match="موجودی"):
        create_order(user, [(variant.pk, 6)], shipping_data)

    variant.refresh_from_db()

    assert variant.stock == initial_stock
    assert not Order.objects.filter(user=user).exists()



@pytest.mark.django_db
def test_create_order_rejects_inactive_variant(user, variant, shipping_data):
    variant.is_active = False
    variant.save(update_fields=["is_active"])

    with pytest.raises(OrderError, match="قابل سفارش نیست"):
        create_order(user, [(variant.pk, 1)], shipping_data)

    variant.refresh_from_db()
    assert variant.stock == 20
    assert not Order.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_create_order_rejects_inactive_product(user, product, variant, shipping_data):
    product.is_active = False
    product.save(update_fields=["is_active"])

    with pytest.raises(OrderError, match="قابل سفارش نیست"):
        create_order(user, [(variant.pk, 1)], shipping_data)

    variant.refresh_from_db()
    assert variant.stock == 20


@pytest.mark.django_db
def test_cancel_order_restores_stock_and_changes_status(order, user, variant):
    # The fixture's order represents one reserved unit.
    variant.stock = 19
    variant.save(update_fields=["stock"])

    cancelled = cancel_order(order.pk, user)

    variant.refresh_from_db()
    assert cancelled.status == Order.Status.CANCELLED
    assert variant.stock == 20


@pytest.mark.django_db
def test_cancel_order_rejects_another_users_order(order, another_user):
    with pytest.raises(OrderError, match="پیدا نشد"):
        cancel_order(order.pk, another_user)


@pytest.mark.django_db
def test_cancel_order_rejects_non_pending_order(order, user):
    order.status = Order.Status.PAID
    order.save(update_fields=["status"])

    with pytest.raises(OrderError, match="در انتظار پرداخت"):
        cancel_order(order.pk, user)


@pytest.mark.django_db
@pytest.mark.parametrize("status", [Order.Status.PENDING, Order.Status.PAID])
def test_admin_cancel_order_cancels_pending_or_paid_order(
    order, variant, status
):
    variant.stock = 19
    variant.save(update_fields=["stock"])
    order.status = status
    order.save(update_fields=["status"])

    assert admin_cancel_order(order.pk) is True

    order.refresh_from_db()
    variant.refresh_from_db()
    assert order.status == Order.Status.CANCELLED
    assert variant.stock == 20


@pytest.mark.django_db
def test_admin_cancel_order_returns_false_for_missing_or_final_order(order):
    assert admin_cancel_order(999999) is False

    order.status = Order.Status.SHIPPED
    order.save(update_fields=["status"])
    assert admin_cancel_order(order.pk) is False


@pytest.mark.django_db
def test_expire_order_restores_stock_when_deadline_passed(order, variant):
    variant.stock = 19
    variant.save(update_fields=["stock"])
    order.expires_at = timezone.now() - timedelta(minutes=1)
    order.save(update_fields=["expires_at"])

    assert expire_order(order.pk) is True

    order.refresh_from_db()
    variant.refresh_from_db()
    assert order.status == Order.Status.EXPIRED
    assert variant.stock == 20


@pytest.mark.django_db
def test_expire_order_does_not_expire_unexpired_order(order):
    assert expire_order(order.pk) is False


@pytest.mark.django_db
def test_expire_order_does_not_expire_paid_order(order):
    order.status = Order.Status.PAID
    order.expires_at = timezone.now() - timedelta(minutes=1)
    order.save(update_fields=["status", "expires_at"])
    assert expire_order(order.pk) is False


@pytest.mark.django_db
def test_mark_as_paid_sets_status_and_paid_at(order):
    assert mark_as_paid(order.pk) is True
    order.refresh_from_db()
    assert order.status == Order.Status.PAID
    assert order.paid_at is not None


@pytest.mark.django_db
def test_mark_as_paid_rejects_expired_or_missing_order(order):
    order.expires_at = timezone.now() - timedelta(minutes=1)
    order.save(update_fields=["expires_at"])
    assert mark_as_paid(order.pk) is False
    assert mark_as_paid(999999) is False


@pytest.mark.django_db
def test_mark_as_paid_rejects_non_pending_order(order):
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status"])
    assert mark_as_paid(order.pk) is False


@pytest.mark.django_db
def test_expire_unpaid_orders_counts_expired_orders(order):
    order.expires_at = timezone.now() - timedelta(minutes=1)
    order.save(update_fields=["expires_at"])

    assert expire_unpaid_orders() == 1
    order.refresh_from_db()
    assert order.status == Order.Status.EXPIRED
