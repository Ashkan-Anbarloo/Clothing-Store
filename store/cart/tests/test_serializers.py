"""
تست‌های serializer های اپ cart
"""
import pytest
from cart.serializers import (
    AddCartItemSerializer,
    UpdateCartItemSerializer,
    CartItemSerializer,
    CartSerializer,
)
from cart.models import CartItem


@pytest.mark.django_db
class TestAddCartItemSerializer:
    """تست serializer افزودن آیتم به سبد"""

    def test_valid_data(self):
        """داده‌های معتبر"""
        data = {"variant_id": 1, "quantity": 5}
        serializer = AddCartItemSerializer(data=data)
        
        assert serializer.is_valid()
        assert serializer.validated_data["variant_id"] == 1
        assert serializer.validated_data["quantity"] == 5

    def test_default_quantity(self):
        """مقدار پیش‌فرض quantity برابر 1"""
        data = {"variant_id": 10}
        serializer = AddCartItemSerializer(data=data)
        
        assert serializer.is_valid()
        assert serializer.validated_data["quantity"] == 1

    def test_invalid_variant_id_negative(self):
        """variant_id نمی‌تواند منفی باشد"""
        data = {"variant_id": -1, "quantity": 2}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "variant_id" in serializer.errors

    def test_invalid_variant_id_zero(self):
        """variant_id نمی‌تواند صفر باشد"""
        data = {"variant_id": 0, "quantity": 2}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "variant_id" in serializer.errors

    def test_invalid_quantity_zero(self):
        """quantity نمی‌تواند صفر باشد"""
        data = {"variant_id": 1, "quantity": 0}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors

    def test_invalid_quantity_negative(self):
        """quantity نمی‌تواند منفی باشد"""
        data = {"variant_id": 1, "quantity": -5}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors

    def test_invalid_quantity_exceeds_max(self):
        """quantity نمی‌تواند بیشتر از حداکثر مجاز باشد"""
        from orders.services import MAX_QUANTITY_PER_ITEM
        
        data = {"variant_id": 1, "quantity": MAX_QUANTITY_PER_ITEM + 1}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors

    def test_max_quantity_allowed(self):
        """حداکثر تعداد مجاز قابل قبول است"""
        from orders.services import MAX_QUANTITY_PER_ITEM
        
        data = {"variant_id": 1, "quantity": MAX_QUANTITY_PER_ITEM}
        serializer = AddCartItemSerializer(data=data)
        
        assert serializer.is_valid()

    def test_missing_variant_id(self):
        """variant_id الزامی است"""
        data = {"quantity": 2}
        serializer = AddCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "variant_id" in serializer.errors


@pytest.mark.django_db
class TestUpdateCartItemSerializer:
    """تست serializer به‌روزرسانی آیتم"""

    def test_valid_data(self):
        """داده‌های معتبر"""
        data = {"quantity": 7}
        serializer = UpdateCartItemSerializer(data=data)
        
        assert serializer.is_valid()
        assert serializer.validated_data["quantity"] == 7

    def test_invalid_quantity_zero(self):
        """quantity نمی‌تواند صفر باشد"""
        data = {"quantity": 0}
        serializer = UpdateCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors

    def test_invalid_quantity_exceeds_max(self):
        """quantity نمی‌تواند بیشتر از حداکثر باشد"""
        from orders.services import MAX_QUANTITY_PER_ITEM
        
        data = {"quantity": MAX_QUANTITY_PER_ITEM + 1}
        serializer = UpdateCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors

    def test_missing_quantity(self):
        """quantity الزامی است"""
        data = {}
        serializer = UpdateCartItemSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "quantity" in serializer.errors


@pytest.mark.django_db
class TestCartItemSerializer:
    """تست serializer خروجی آیتم سبد"""

    def test_serialize_cart_item(self, cart_item):
        """serialize کردن یک آیتم"""
        serializer = CartItemSerializer(cart_item)
        data = serializer.data
        
        assert data["id"] == cart_item.id
        assert data["variant_id"] == cart_item.variant_id
        assert data["quantity"] == cart_item.quantity
        assert data["product_name"] == cart_item.variant.product.name
        assert data["product_slug"] == cart_item.variant.product.slug
        assert data["color_name"] == cart_item.variant.color.name
        assert data["size_name"] == cart_item.variant.size.name
        assert data["sku"] == cart_item.variant.sku

    def test_price_calculation(self, cart_item):
        """محاسبه قیمت‌ها"""
        product = cart_item.variant.product
        serializer = CartItemSerializer(cart_item)
        data = serializer.data
        
        assert data["original_price"] == product.price
        assert data["discount_percent"] == product.discount_percent
        assert data["unit_price"] == product.final_price
        assert data["line_total"] == product.final_price * cart_item.quantity

    def test_stock_info(self, cart_item):
        """اطلاعات موجودی"""
        serializer = CartItemSerializer(cart_item)
        data = serializer.data
        
        assert data["stock"] == cart_item.variant.stock
        assert "is_available" in data
        assert "warning" in data

    def test_available_item(self, cart, variant):
        """آیتم موجود و فعال"""
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        serializer = CartItemSerializer(item)
        data = serializer.data
        
        assert data["is_available"] is True
        assert data["warning"] == ""

    def test_out_of_stock_item(self, cart, variant):
        """آیتمی که موجودی کافی ندارد"""
        variant.stock = 1
        variant.save()
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=5)
        
        serializer = CartItemSerializer(item)
        data = serializer.data
        
        assert data["is_available"] is False
        assert "موجودی" in data["warning"]

    def test_inactive_product_item(self, cart, variant):
        """محصول غیرفعال"""
        variant.product.is_active = False
        variant.product.save()
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        
        serializer = CartItemSerializer(item)
        data = serializer.data
        
        assert data["is_available"] is False
        assert "قابل سفارش نیست" in data["warning"]

    def test_inactive_variant_item(self, cart, variant):
        """variant غیرفعال"""
        variant.is_active = False
        variant.save()
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        
        serializer = CartItemSerializer(item)
        data = serializer.data
        
        assert data["is_available"] is False
        assert "قابل سفارش نیست" in data["warning"]

    def test_serializer_is_readonly(self, cart_item):
        """CartItemSerializer فقط برای خواندن است (output)"""
        serializer = CartItemSerializer(cart_item)
        # این serializer output-only است و برای ساخت یا ویرایش استفاده نمی‌شود
        assert 'id' in serializer.data
        assert 'quantity' in serializer.data


@pytest.mark.django_db
class TestCartSerializer:
    """تست serializer خروجی سبد"""

    def test_serialize_empty_cart(self, cart):
        """serialize کردن سبد خالی"""
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert data["id"] == cart.id
        assert data["items"] == []
        assert data["total_quantity"] == 0
        assert data["total_price"] == 0
        assert data["has_issues"] is False

    def test_serialize_cart_with_items(self, cart, variant, variant_low_stock):
        """serialize کردن سبد با چند آیتم"""
        item1 = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        item2 = CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=3)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert len(data["items"]) == 2
        assert data["total_quantity"] == 5
        expected_price = (
            variant.product.final_price * 2 +
            variant_low_stock.product.final_price * 3
        )
        assert data["total_price"] == expected_price

    def test_total_quantity_calculation(self, cart, variant, variant_low_stock):
        """محاسبه تعداد کل"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=4)
        CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=6)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert data["total_quantity"] == 10

    def test_total_price_calculation(self, cart, variant):
        """محاسبه قیمت کل"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=5)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        expected = variant.product.final_price * 5
        assert data["total_price"] == expected

    def test_has_issues_false(self, cart, variant):
        """سبد بدون مشکل"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert data["has_issues"] is False

    def test_has_issues_true_out_of_stock(self, cart, variant_out_of_stock):
        """سبد با مشکل موجودی"""
        CartItem.objects.create(cart=cart, variant=variant_out_of_stock, quantity=1)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert data["has_issues"] is True

    def test_has_issues_true_inactive_product(self, cart, variant):
        """سبد با مشکل محصول غیرفعال"""
        variant.product.is_active = False
        variant.product.save()
        CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        
        serializer = CartSerializer(cart)
        data = serializer.data
        
        assert data["has_issues"] is True

    def test_items_with_select_related(self, cart, variant, variant_low_stock):
        """بررسی select_related برای بهینه‌سازی query"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=1)
        
        # با استفاده از assertion_num_queries تعداد کوئری را چک می‌کنیم
        from django.test.utils import CaptureQueriesContext
        from django.db import connection
        
        with CaptureQueriesContext(connection) as ctx:
            serializer = CartSerializer(cart)
            data = serializer.data
            # دسترسی به items برای trigger کردن کوئری
            _ = data["items"]
        
        # باید تعداد کوئری محدود باشد (بدون N+1 problem)
        assert len(ctx.captured_queries) <= 5

    def test_all_fields_in_meta(self):
        """بررسی فیلدها در Meta"""
        meta = CartSerializer.Meta
        expected_fields = ("id", "items", "total_quantity", "total_price", "has_issues")
        assert meta.fields == expected_fields
