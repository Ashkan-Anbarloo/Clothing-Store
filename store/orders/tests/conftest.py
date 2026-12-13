from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from products.models import Category, Color, Product, ProductVariant, Size


@pytest.fixture
def user(db):
    return User.objects.create(
        phone="09123456789",
        first_name="Test",
        last_name="User",
        is_active=True,
    )


@pytest.fixture
def another_user(db):
    return User.objects.create(
        phone="09987654321",
        first_name="Another",
        last_name="User",
        is_active=True,
    )


@pytest.fixture
def inactive_user(db):
    return User.objects.create(
        phone="09111111111",
        first_name="Inactive",
        last_name="User",
        is_active=False,
    )


@pytest.fixture
def incomplete_user(db):
    return User.objects.create(
        phone="09222222222",
        first_name="",
        last_name="",
        is_active=True,
    )


@pytest.fixture
def category(db):
    return Category.objects.create(
        name="لباس",
        slug="clothes",
        is_active=True,
    )


@pytest.fixture
def color(db):
    return Color.objects.create(name="مشکی", hex_code="#000000")


@pytest.fixture
def size(db):
    return Size.objects.create(name="L", order=1)


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category,
        name="تیشرت تست",
        slug="test-tshirt",
        description="محصول آزمایشی",
        price=1_000_000,
        discount_percent=10,
        is_active=True,
    )


@pytest.fixture
def variant(db, product, color, size):
    return ProductVariant.objects.create(
        product=product,
        color=color,
        size=size,
        stock=20,
        sku="TEST-SKU-001",
        is_active=True,
    )


@pytest.fixture
def second_variant(db, product):
    from products.models import Color, Size, ProductVariant

    color = Color.objects.create(name="سفید", hex_code="#FFFFFF")
    size = Size.objects.create(name="M", order=2)
    return ProductVariant.objects.create(
        product=product,
        color=color,
        size=size,
        stock=7,
        sku="TEST-SKU-002",
        is_active=True,
    )


@pytest.fixture
def shipping_data():
    return {
        "recipient_name": "کاربر آزمایشی",
        "recipient_phone": "09123456789",
        "province": "خراسان شمالی",
        "city": "بجنورد",
        "address": "خیابان نمونه، پلاک ۱",
        "postal_code": "1234567890",
    }


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def authenticated_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def order(db, user, variant, shipping_data):
    from datetime import timedelta
    from django.utils import timezone
    from orders.models import Order, OrderItem

    obj = Order.objects.create(
        user=user,
        expires_at=timezone.now() + timedelta(minutes=30),
        total_price=900_000,
        **shipping_data,
    )
    OrderItem.objects.create(
        order=obj,
        variant=variant,
        product_name=variant.product.name,
        color_name=variant.color.name,
        size_name=variant.size.name,
        sku=variant.sku,
        original_price=variant.product.price,
        discount_percent=variant.product.discount_percent,
        unit_price=variant.product.final_price,
        quantity=1,
    )
    return obj
