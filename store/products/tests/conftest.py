import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from products.models import Category, Color, Product, ProductVariant, Size


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    User = get_user_model()
    # ساخت مستقیم، مستقل از امضای متدهای سفارشی UserManager
    return User.objects.create(
        phone="09123456789",
        first_name="علی",
        last_name="رضایی",
        is_active=True,
    )


@pytest.fixture
def other_user(db):
    User = get_user_model()
    return User.objects.create(
        phone="09123456780",
        first_name="مینا",
        last_name="احمدی",
        is_active=True,
    )


@pytest.fixture
def category(db):
    return Category.objects.create(
        name="لباس مردانه", slug="mens-clothes", is_active=True
    )


@pytest.fixture
def inactive_category(db):
    return Category.objects.create(
        name="دسته غیرفعال", slug="inactive-category", is_active=False
    )


@pytest.fixture
def color(db):
    return Color.objects.create(name="مشکی", hex_code="#000000")


@pytest.fixture
def second_color(db):
    return Color.objects.create(name="سفید", hex_code="#FFFFFF")


@pytest.fixture
def size(db):
    return Size.objects.create(name="L", order=1)


@pytest.fixture
def second_size(db):
    return Size.objects.create(name="XL", order=2)


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category,
        name="تی‌شرت ساده",
        slug="plain-tshirt",
        description="تی‌شرت نخی",
        price=500000,
        discount_percent=10,
        is_active=True,
    )


@pytest.fixture
def inactive_product(db, inactive_category):
    return Product.objects.create(
        category=inactive_category,
        name="محصول غیرفعال",
        slug="inactive-product",
        price=300000,
        is_active=True,
    )


@pytest.fixture
def variant(db, product, color, size):
    return ProductVariant.objects.create(
        product=product, color=color, size=size,
        stock=5, sku="TS-BLK-L", is_active=True,
    )
