"""
تست‌های مدل‌های Cart و CartItem
"""
import pytest
from django.db import IntegrityError
from django.db.utils import DataError
from cart.models import Cart, CartItem


@pytest.mark.django_db
class TestCartModel:
    """تست مدل Cart"""

    def test_cart_creation(self, user):
        """ساخت سبد خرید برای یک کاربر"""
        cart = Cart.objects.create(user=user)
        assert cart.user == user
        assert cart.created_at is not None
        assert cart.updated_at is not None
        assert str(cart) == f"سبد {user}"

    def test_cart_one_per_user(self, user):
        """هر کاربر فقط یک سبد می‌تواند داشته باشد"""
        Cart.objects.create(user=user)
        with pytest.raises(IntegrityError):
            Cart.objects.create(user=user)

    def test_cart_cascade_delete_with_user(self, cart):
        """حذف کاربر، سبد را هم حذف می‌کند"""
        user = cart.user
        user_id = user.id
        cart_id = cart.id
        
        user.delete()
        
        assert not Cart.objects.filter(id=cart_id).exists()

    def test_cart_related_name(self, user):
        """دسترسی به سبد از طریق user.cart"""
        cart = Cart.objects.create(user=user)
        assert user.cart == cart

    def test_multiple_carts_different_users(self, user, user2):
        """کاربران مختلف می‌توانند سبدهای جداگانه داشته باشند"""
        cart1 = Cart.objects.create(user=user)
        cart2 = Cart.objects.create(user=user2)
        
        assert cart1.user != cart2.user
        assert Cart.objects.count() == 2


@pytest.mark.django_db
class TestCartItemModel:
    """تست مدل CartItem"""

    def test_cart_item_creation(self, cart, variant):
        """ساخت یک آیتم در سبد"""
        item = CartItem.objects.create(
            cart=cart,
            variant=variant,
            quantity=5
        )
        assert item.cart == cart
        assert item.variant == variant
        assert item.quantity == 5
        assert item.created_at is not None
        assert item.updated_at is not None
        assert str(item) == f"{variant.id} × 5"

    def test_cart_item_default_quantity(self, cart, variant):
        """مقدار پیش‌فرض quantity برابر 1 است"""
        item = CartItem.objects.create(cart=cart, variant=variant)
        assert item.quantity == 1

    def test_cart_item_unique_variant_per_cart(self, cart, variant):
        """هر variant فقط یک بار در یک سبد می‌تواند باشد"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        
        with pytest.raises(IntegrityError):
            CartItem.objects.create(cart=cart, variant=variant, quantity=3)

    def test_cart_item_same_variant_different_carts(self, user, user2, variant):
        """variant یکسان می‌تواند در سبدهای مختلف باشد"""
        cart1 = Cart.objects.create(user=user)
        cart2 = Cart.objects.create(user=user2)
        
        item1 = CartItem.objects.create(cart=cart1, variant=variant, quantity=2)
        item2 = CartItem.objects.create(cart=cart2, variant=variant, quantity=3)
        
        assert item1.variant == item2.variant
        assert item1.cart != item2.cart

    def test_cart_item_quantity_constraint_positive(self, cart, variant):
        """quantity باید حداقل 1 باشد - constraint چک می‌شود"""
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        item.quantity = 0
        
        with pytest.raises(IntegrityError):
            item.save()

    def test_cart_item_ordering(self, cart, variant, variant_low_stock):
        """آیتم‌ها بر اساس created_at مرتب می‌شوند"""
        item1 = CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        item2 = CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=2)
        
        items = list(cart.items.all())
        assert items[0] == item1
        assert items[1] == item2

    def test_cart_item_cascade_delete_with_cart(self, cart_item):
        """حذف سبد، آیتم‌ها را هم حذف می‌کند"""
        cart = cart_item.cart
        item_id = cart_item.id
        
        cart.delete()
        
        assert not CartItem.objects.filter(id=item_id).exists()

    def test_cart_item_cascade_delete_with_variant(self, cart_item):
        """حذف variant، آیتم‌های سبد را هم حذف می‌کند (CASCADE)"""
        variant = cart_item.variant
        item_id = cart_item.id
        
        variant.delete()
        
        assert not CartItem.objects.filter(id=item_id).exists()

    def test_cart_item_related_names(self, cart, variant):
        """بررسی related_name ها"""
        item = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        
        # از cart به items
        assert item in cart.items.all()
        
        # از variant به cart_items
        assert item in variant.cart_items.all()

    def test_cart_item_update_quantity(self, cart_item):
        """به‌روزرسانی تعداد آیتم"""
        original_quantity = cart_item.quantity
        cart_item.quantity = 10
        cart_item.save()
        
        cart_item.refresh_from_db()
        assert cart_item.quantity == 10
        assert cart_item.quantity != original_quantity

    def test_cart_multiple_items(self, cart, variant, variant_low_stock):
        """یک سبد می‌تواند چندین آیتم داشته باشد"""
        item1 = CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        item2 = CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=1)
        
        assert cart.items.count() == 2
        assert item1 in cart.items.all()
        assert item2 in cart.items.all()

    def test_cart_item_updated_at_changes(self, cart_item):
        """updated_at هنگام تغییر به‌روز می‌شود"""
        old_updated_at = cart_item.updated_at
        
        import time
        time.sleep(0.01)  # کمی صبر کنیم
        
        cart_item.quantity = 5
        cart_item.save()
        cart_item.refresh_from_db()
        
        assert cart_item.updated_at > old_updated_at
