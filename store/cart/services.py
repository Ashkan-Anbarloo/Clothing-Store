from django.db import transaction

from orders.services import MAX_QUANTITY_PER_ITEM
from products.models import ProductVariant

from .models import Cart, CartItem

MAX_ITEMS_PER_CART = 50


class CartError(Exception):
    """خطایی که پیامش برای کاربر نمایش داده می‌شود."""


def get_cart(user):
    """سبد کاربر را برمی‌گرداند؛ اگر نبود می‌سازد."""
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def _check_quantity(quantity):
    if quantity < 1:
        raise CartError("تعداد باید حداقل ۱ باشد.")
    if quantity > MAX_QUANTITY_PER_ITEM:
        raise CartError(
            f"حداکثر تعداد هر کالا {MAX_QUANTITY_PER_ITEM} عدد است."
        )


def _check_variant(variant, quantity):
    product = variant.product
    if not (variant.is_active and product.is_active):
        raise CartError(f"«{product.name}» در حال حاضر قابل سفارش نیست.")
    if variant.stock < quantity:
        raise CartError(f"موجودی «{product.name}» کافی نیست.")


@transaction.atomic
def add_item(user, variant_id, quantity=1):
    """افزودن کالا؛ اگر از قبل در سبد بود، تعداد جمع می‌شود."""
    _check_quantity(quantity)
    cart = get_cart(user)

    try:
        variant = ProductVariant.objects.select_related("product").get(
            pk=variant_id
        )
    except ProductVariant.DoesNotExist:
        raise CartError("کالا پیدا نشد.")

    item = (
        CartItem.objects.select_for_update()
        .filter(cart=cart, variant=variant)
        .first()
    )

    if item:
        new_qty = item.quantity + quantity
        _check_quantity(new_qty)
        _check_variant(variant, new_qty)
        item.quantity = new_qty
        item.save(update_fields=["quantity", "updated_at"])
    else:
        if cart.items.count() >= MAX_ITEMS_PER_CART:
            raise CartError(
                f"حداکثر {MAX_ITEMS_PER_CART} کالای متفاوت در سبد مجاز است."
            )
        _check_variant(variant, quantity)
        item = CartItem.objects.create(
            cart=cart, variant=variant, quantity=quantity
        )

    cart.save(update_fields=["updated_at"])
    return item


@transaction.atomic
def update_item(user, item_id, quantity):
    """تعیین مستقیم تعداد یک آیتم."""
    _check_quantity(quantity)
    try:
        item = CartItem.objects.select_for_update().select_related(
            "variant__product"
        ).get(pk=item_id, cart__user=user)
    except CartItem.DoesNotExist:
        raise CartError("آیتم پیدا نشد.")

    _check_variant(item.variant, quantity)
    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])
    return item


@transaction.atomic
def remove_item(user, item_id):
    """حذف یک آیتم از سبد."""
    deleted, _ = CartItem.objects.filter(pk=item_id, cart__user=user).delete()
    if not deleted:
        raise CartError("آیتم پیدا نشد.")


@transaction.atomic
def clear_cart(user):
    """خالی کردن کل سبد."""
    CartItem.objects.filter(cart__user=user).delete()

