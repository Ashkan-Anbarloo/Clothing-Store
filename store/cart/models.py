from django.conf import settings
from django.db import models
from django.db.models import Q


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="کاربر",
        on_delete=models.CASCADE,
        related_name="cart",
    )
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین ویرایش", auto_now=True)

    class Meta:
        verbose_name = "سبد خرید"
        verbose_name_plural = "سبدهای خرید"

    def __str__(self):
        return f"سبد {self.user}"


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        verbose_name="سبد",
        on_delete=models.CASCADE,
        related_name="items",
    )
    variant = models.ForeignKey(
        "products.ProductVariant",
        verbose_name="تنوع محصول",
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    quantity = models.PositiveSmallIntegerField("تعداد", default=1)
    created_at = models.DateTimeField("تاریخ افزودن", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین ویرایش", auto_now=True)

    class Meta:
        verbose_name = "آیتم سبد"
        verbose_name_plural = "آیتم‌های سبد"
        ordering = ("created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "variant"], name="cartitem_unique_variant"
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1), name="cartitem_quantity_gte_1"
            ),
        ]

    def __str__(self):
        return f"{self.variant_id} × {self.quantity}"
