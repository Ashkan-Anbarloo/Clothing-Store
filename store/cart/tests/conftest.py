"""
Fixture های مشترک برای تست‌های اپ cart
"""
import pytest
from django.contrib.auth import get_user_model
from products.models import Category, Color, Size, Product, ProductVariant
from cart.models import Cart, CartItem

User = get_user_model()


@pytest.fixture
def user(db):
    """کاربر معمولی با نام کامل (verified)"""
    return User.objects.create_user(
        phone="09121234567",
        password="testpass123",
        first_name="علی",
        last_name="احمدی",
    )


@pytest.fixture
def user2(db):
    """کاربر دوم برای تست isolation"""
    return User.objects.create_user(
        phone="09129876543",
        password="testpass123",
        first_name="مریم",
        last_name="رضایی",
    )


@pytest.fixture
def unverified_user(db):
    """کاربر بدون نام کامل (غیر verified)"""
    return User.objects.create_user(
        phone="09131111111",
        password="testpass123",
        first_name="",
        last_name="",
    )


@pytest.fixture
def category(db):
    """دسته‌بندی پیش‌فرض"""
    return Category.objects.create(
        name="لباس مردانه",
        slug="mens-clothing",
        is_active=True,
    )


@pytest.fixture
def color_red(db):
    """رنگ قرمز"""
    return Color.objects.create(name="قرمز", hex_code="#FF0000")


@pytest.fixture
def color_blue(db):
    """رنگ آبی"""
    return Color.objects.create(name="آبی", hex_code="#0000FF")


@pytest.fixture
def size_m(db):
    """سایز M"""
    return Size.objects.create(name="M", order=2)


@pytest.fixture
def size_l(db):
    """سایز L"""
    return Size.objects.create(name="L", order=3)


@pytest.fixture
def product(db, category):
    """محصول فعال با قیمت و تخفیف"""
    return Product.objects.create(
        category=category,
        name="تیشرت مشکی",
        slug="black-tshirt",
        description="تیشرت نخی با کیفیت",
        price=100000,
        discount_percent=10,
        is_active=True,
    )


@pytest.fixture
def product_inactive(db, category):
    """محصول غیرفعال"""
    return Product.objects.create(
        category=category,
        name="تیشرت خاکستری",
        slug="gray-tshirt",
        price=80000,
        is_active=False,
    )


@pytest.fixture
def variant(db, product, color_red, size_m):
    """تنوع فعال با موجودی کافی"""
    return ProductVariant.objects.create(
        product=product,
        color=color_red,
        size=size_m,
        stock=50,
        sku="TSH-RED-M",
        is_active=True,
    )


@pytest.fixture
def variant_low_stock(db, product, color_red, size_l):
    """تنوع با موجودی کم"""
    return ProductVariant.objects.create(
        product=product,
        color=color_red,
        size=size_l,
        stock=2,
        sku="TSH-RED-L",
        is_active=True,
    )


@pytest.fixture
def variant_out_of_stock(db, product, color_blue, size_m):
    """تنوع بدون موجودی"""
    return ProductVariant.objects.create(
        product=product,
        color=color_blue,
        size=size_m,
        stock=0,
        sku="TSH-BLUE-M",
        is_active=True,
    )


@pytest.fixture
def variant_inactive(db, product_inactive, color_blue, size_l):
    """تنوع غیرفعال"""
    return ProductVariant.objects.create(
        product=product_inactive,
        color=color_blue,
        size=size_l,
        stock=10,
        sku="TSH-GRAY-L",
        is_active=False,
    )


@pytest.fixture
def cart(db, user):
    """سبد خرید خالی برای user"""
    cart, _ = Cart.objects.get_or_create(user=user)
    # پاک کردن آیتم‌های احتمالی از تست‌های قبلی
    cart.items.all().delete()
    return cart


@pytest.fixture
def cart_with_item(db, cart, variant):
    """سبد با یک آیتم"""
    CartItem.objects.create(cart=cart, variant=variant, quantity=2)
    return cart


@pytest.fixture
def cart_item(db, cart, variant):
    """یک آیتم در سبد"""
    return CartItem.objects.create(cart=cart, variant=variant, quantity=3)


@pytest.fixture
def api_client():
    """REST framework API client"""
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def authenticated_client(api_client, user):
    """کلاینت با احراز هویت user معمولی"""
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def unverified_client(api_client, unverified_user):
    """کلاینت با احراز هویت user غیر verified"""
    api_client.force_authenticate(user=unverified_user)
    return api_client


@pytest.fixture
def authenticated_client2(user2):
    """کلاینت با احراز هویت user2 برای تست isolation"""
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=user2)
    return client


@pytest.fixture
def cart_with_items(db, cart, variant, variant_low_stock):
    """سبد با چند آیتم مختلف"""
    CartItem.objects.create(cart=cart, variant=variant, quantity=3)
    CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=4)
    return cart
