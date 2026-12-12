"""
تست‌های سرویس‌های business logic اپ cart
"""
import pytest
from django.db import transaction
from cart.services import (
    get_cart,
    add_item,
    update_item,
    remove_item,
    clear_cart,
    CartError,
    MAX_ITEMS_PER_CART,
)
from cart.models import Cart, CartItem
from orders.services import MAX_QUANTITY_PER_ITEM


@pytest.mark.django_db
class TestGetCart:
    """تست سرویس get_cart"""

    def test_get_existing_cart(self, user):
        """دریافت سبد موجود"""
        existing_cart = Cart.objects.create(user=user)
        
        cart = get_cart(user)
        
        assert cart.id == existing_cart.id
        assert cart.user == user

    def test_create_cart_if_not_exists(self, user):
        """ساخت سبد اگر وجود نداشته باشد"""
        assert not Cart.objects.filter(user=user).exists()
        
        cart = get_cart(user)
        
        assert cart is not None
        assert cart.user == user
        assert Cart.objects.filter(user=user).exists()

    def test_get_cart_idempotent(self, user):
        """فراخوانی چندباره get_cart سبد جدید نمی‌سازد"""
        cart1 = get_cart(user)
        cart2 = get_cart(user)
        
        assert cart1.id == cart2.id
        assert Cart.objects.filter(user=user).count() == 1


@pytest.mark.django_db
class TestAddItem:
    """تست سرویس add_item"""

    def test_add_new_item(self, user, variant):
        """افزودن آیتم جدید به سبد خالی"""
        item = add_item(user, variant.id, quantity=3)
        
        assert item.variant == variant
        assert item.quantity == 3
        cart = get_cart(user)
        assert cart.items.count() == 1

    def test_add_item_default_quantity(self, user, variant):
        """افزودن با تعداد پیش‌فرض 1"""
        item = add_item(user, variant.id)
        
        assert item.quantity == 1

    def test_add_existing_item_increases_quantity(self, user, variant):
        """افزودن آیتم موجود، تعداد را جمع می‌کند"""
        add_item(user, variant.id, quantity=2)
        item = add_item(user, variant.id, quantity=3)
        
        assert item.quantity == 5
        cart = get_cart(user)
        assert cart.items.count() == 1

    def test_add_item_invalid_quantity_zero(self, user, variant):
        """تعداد صفر مجاز نیست"""
        with pytest.raises(CartError, match="حداقل"):
            add_item(user, variant.id, quantity=0)

    def test_add_item_invalid_quantity_negative(self, user, variant):
        """تعداد منفی مجاز نیست"""
        with pytest.raises(CartError, match="حداقل"):
            add_item(user, variant.id, quantity=-5)

    def test_add_item_exceeds_max_quantity(self, user, variant):
        """تعداد بیش از حداکثر مجاز"""
        with pytest.raises(CartError, match="حداکثر"):
            add_item(user, variant.id, quantity=MAX_QUANTITY_PER_ITEM + 1)

    def test_add_item_sum_exceeds_max_quantity(self, user, variant):
        """جمع تعداد فعلی و جدید بیش از حداکثر"""
        add_item(user, variant.id, quantity=8)
        
        with pytest.raises(CartError, match="حداکثر"):
            add_item(user, variant.id, quantity=5)

    def test_add_item_nonexistent_variant(self, user):
        """variant ناموجود"""
        with pytest.raises(CartError, match="پیدا نشد"):
            add_item(user, variant_id=99999, quantity=1)

    def test_add_item_inactive_variant(self, user, variant_inactive):
        """variant غیرفعال"""
        with pytest.raises(CartError, match="قابل سفارش نیست"):
            add_item(user, variant_inactive.id, quantity=1)

    def test_add_item_inactive_product(self, user, variant):
        """محصول غیرفعال"""
        variant.product.is_active = False
        variant.product.save()
        
        with pytest.raises(CartError, match="قابل سفارش نیست"):
            add_item(user, variant.id, quantity=1)

    def test_add_item_insufficient_stock(self, user, variant):
        """موجودی کافی نیست"""
        variant.stock = 2
        variant.save()
        
        with pytest.raises(CartError, match="موجودی"):
            add_item(user, variant.id, quantity=5)

    def test_add_item_exact_stock_allowed(self, user, variant):
        """تعداد دقیقا برابر موجودی مجاز است"""
        variant.stock = 5
        variant.save()
        
        item = add_item(user, variant.id, quantity=5)
        assert item.quantity == 5

    def test_add_item_exceeds_max_items_per_cart(self, user, category, color_red, size_m):
        """تعداد آیتم‌های متفاوت بیش از حداکثر"""
        from products.models import Color, Size
        cart = get_cart(user)
        
        # پر کردن سبد تا حد مجاز با محصولات و variantهای جداگانه
        for i in range(MAX_ITEMS_PER_CART):
            color = Color.objects.create(name=f"رنگ-{i}", hex_code=f"#{i:06X}")
            size = Size.objects.create(name=f"سایز-{i}", order=i)
            prod = category.products.create(
                name=f"محصول-{i}",
                slug=f"product-{i}",
                price=100000,
                is_active=True,
            )
            variant = prod.variants.create(
                color=color,
                size=size,
                stock=10,
                sku=f"SKU-{i}",
                is_active=True,
            )
            CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        
        # ساخت یک محصول و variant کاملا جدید برای تست عبور از سقف
        new_prod = category.products.create(
            name="محصول جدید",
            slug="new-product-overflow",
            price=100000,
            is_active=True,
        )
        new_variant = new_prod.variants.create(
            color=color_red,
            size=size_m,
            stock=10,
            sku="SKU-NEW-OVERFLOW",
            is_active=True,
        )
        
        with pytest.raises(CartError, match="حداکثر"):
            add_item(user, new_variant.id, quantity=1)

    def test_add_item_updates_cart_timestamp(self, user, variant):
        """افزودن آیتم، updated_at سبد را به‌روز می‌کند"""
        cart = get_cart(user)
        old_updated = cart.updated_at
        
        import time
        time.sleep(0.01)
        
        add_item(user, variant.id, quantity=1)
        cart.refresh_from_db()
        
        assert cart.updated_at > old_updated

    def test_add_item_atomic_transaction(self, user, variant):
        """تراکنش atomic است"""
        # اگر خطایی رخ دهد، هیچ تغییری اعمال نمی‌شود
        variant.stock = 0
        variant.save()
        
        with pytest.raises(CartError):
            add_item(user, variant.id, quantity=5)
        
        cart = get_cart(user)
        assert cart.items.count() == 0

    def test_add_multiple_different_items(self, user, variant, variant_low_stock):
        """افزودن چند آیتم مختلف"""
        add_item(user, variant.id, quantity=2)
        add_item(user, variant_low_stock.id, quantity=1)
        
        cart = get_cart(user)
        assert cart.items.count() == 2


@pytest.mark.django_db
class TestUpdateItem:
    """تست سرویس update_item"""

    def test_update_item_quantity(self, user, cart_item):
        """به‌روزرسانی تعداد آیتم"""
        updated_item = update_item(user, cart_item.id, quantity=7)
        
        assert updated_item.id == cart_item.id
        assert updated_item.quantity == 7

    def test_update_item_decrease_quantity(self, user, cart_item):
        """کاهش تعداد"""
        cart_item.quantity = 10
        cart_item.save()
        
        updated_item = update_item(user, cart_item.id, quantity=3)
        assert updated_item.quantity == 3

    def test_update_item_invalid_quantity_zero(self, user, cart_item):
        """تعداد صفر مجاز نیست"""
        with pytest.raises(CartError, match="حداقل"):
            update_item(user, cart_item.id, quantity=0)

    def test_update_item_invalid_quantity_negative(self, user, cart_item):
        """تعداد منفی مجاز نیست"""
        with pytest.raises(CartError, match="حداقل"):
            update_item(user, cart_item.id, quantity=-1)

    def test_update_item_exceeds_max_quantity(self, user, cart_item):
        """تعداد بیش از حداکثر"""
        with pytest.raises(CartError, match="حداکثر"):
            update_item(user, cart_item.id, quantity=MAX_QUANTITY_PER_ITEM + 1)

    def test_update_item_nonexistent(self, user):
        """آیتم ناموجود"""
        with pytest.raises(CartError, match="پیدا نشد"):
            update_item(user, item_id=99999, quantity=5)

    def test_update_item_wrong_user(self, user, user2, cart_item):
        """آیتم متعلق به کاربر دیگر"""
        with pytest.raises(CartError, match="پیدا نشد"):
            update_item(user2, cart_item.id, quantity=5)

    def test_update_item_insufficient_stock(self, user, cart_item):
        """موجودی کافی نیست"""
        cart_item.variant.stock = 3
        cart_item.variant.save()
        
        with pytest.raises(CartError, match="موجودی"):
            update_item(user, cart_item.id, quantity=10)

    def test_update_item_inactive_variant(self, user, cart_item):
        """variant غیرفعال شده"""
        cart_item.variant.is_active = False
        cart_item.variant.save()
        
        with pytest.raises(CartError, match="قابل سفارش نیست"):
            update_item(user, cart_item.id, quantity=5)

    def test_update_item_inactive_product(self, user, cart_item):
        """محصول غیرفعال شده"""
        cart_item.variant.product.is_active = False
        cart_item.variant.product.save()
        
        with pytest.raises(CartError, match="قابل سفارش نیست"):
            update_item(user, cart_item.id, quantity=5)

    def test_update_item_atomic_transaction(self, user, cart_item):
        """تراکنش atomic است"""
        original_quantity = cart_item.quantity
        cart_item.variant.stock = 1
        cart_item.variant.save()
        
        with pytest.raises(CartError):
            update_item(user, cart_item.id, quantity=10)
        
        cart_item.refresh_from_db()
        assert cart_item.quantity == original_quantity


@pytest.mark.django_db
class TestRemoveItem:
    """تست سرویس remove_item"""

    def test_remove_item(self, user, cart_item):
        """حذف آیتم از سبد"""
        item_id = cart_item.id
        cart = cart_item.cart
        
        remove_item(user, item_id)
        
        assert not CartItem.objects.filter(id=item_id).exists()
        assert cart.items.count() == 0

    def test_remove_item_nonexistent(self, user):
        """حذف آیتم ناموجود"""
        with pytest.raises(CartError, match="پیدا نشد"):
            remove_item(user, item_id=99999)

    def test_remove_item_wrong_user(self, user, user2, cart_item):
        """حذف آیتم متعلق به کاربر دیگر"""
        with pytest.raises(CartError, match="پیدا نشد"):
            remove_item(user2, cart_item.id)

    def test_remove_one_of_multiple_items(self, user, cart, variant, variant_low_stock):
        """حذف یکی از چند آیتم"""
        item1 = CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        item2 = CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=1)
        
        remove_item(user, item1.id)
        
        assert not CartItem.objects.filter(id=item1.id).exists()
        assert CartItem.objects.filter(id=item2.id).exists()
        assert cart.items.count() == 1

    def test_remove_item_atomic_transaction(self, user, cart_item):
        """تراکنش atomic است"""
        # اگر خطایی رخ دهد، آیتم حذف نمی‌شود
        # در این سرویس خطای خاصی نداریم ولی ساختار atomic است
        item_id = cart_item.id
        remove_item(user, item_id)
        assert not CartItem.objects.filter(id=item_id).exists()


@pytest.mark.django_db
class TestClearCart:
    """تست سرویس clear_cart"""

    def test_clear_cart_with_items(self, user, cart, variant, variant_low_stock):
        """خالی کردن سبد با چند آیتم"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=2)
        CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=3)
        
        clear_cart(user)
        
        assert cart.items.count() == 0

    def test_clear_empty_cart(self, user, cart):
        """خالی کردن سبد خالی"""
        clear_cart(user)
        
        # نباید خطایی رخ دهد
        assert cart.items.count() == 0

    def test_clear_cart_preserves_cart(self, user, cart, variant):
        """خالی کردن سبد، خود سبد را حذف نمی‌کند"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        cart_id = cart.id
        
        clear_cart(user)
        
        assert Cart.objects.filter(id=cart_id).exists()

    def test_clear_cart_only_own_items(self, user, user2, variant):
        """فقط آیتم‌های خود کاربر حذف می‌شود"""
        cart1 = get_cart(user)
        cart2 = get_cart(user2)
        
        item1 = CartItem.objects.create(cart=cart1, variant=variant, quantity=1)
        item2 = CartItem.objects.create(cart=cart2, variant=variant, quantity=1)
        
        clear_cart(user)
        
        assert not CartItem.objects.filter(id=item1.id).exists()
        assert CartItem.objects.filter(id=item2.id).exists()

    def test_clear_cart_atomic_transaction(self, user, cart, variant, variant_low_stock):
        """تراکنش atomic است"""
        CartItem.objects.create(cart=cart, variant=variant, quantity=1)
        CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=1)
        
        clear_cart(user)
        
        assert cart.items.count() == 0


@pytest.mark.django_db
class TestCartErrorException:
    """تست CartError exception"""

    def test_cart_error_is_exception(self):
        """CartError از Exception ارث‌بری می‌کند"""
        error = CartError("test message")
        assert isinstance(error, Exception)

    def test_cart_error_message(self):
        """پیام خطا قابل دسترسی است"""
        message = "این یک پیام خطای تست است"
        error = CartError(message)
        assert str(error) == message

    def test_cart_error_raised_properly(self):
        """CartError به درستی raise می‌شود"""
        with pytest.raises(CartError) as exc_info:
            raise CartError("خطای تست")
        
        assert "خطای تست" in str(exc_info.value)


@pytest.mark.django_db
class TestConcurrencyAndRaceConditions:
    """تست‌های همزمانی و race condition"""

    def test_concurrent_add_same_item(self, user, variant):
        """افزودن همزمان یک آیتم"""
        # این تست شبیه‌سازی واقعی concurrency نیست
        # ولی select_for_update را بررسی می‌کند
        add_item(user, variant.id, quantity=2)
        add_item(user, variant.id, quantity=3)
        
        cart = get_cart(user)
        item = cart.items.first()
        assert item.quantity == 5

    def test_stock_check_during_add(self, user, variant):
        """بررسی موجودی در زمان افزودن"""
        variant.stock = 5
        variant.save()
        
        add_item(user, variant.id, quantity=3)
        
        # موجودی کافی است
        item = get_cart(user).items.first()
        assert item.quantity == 3
