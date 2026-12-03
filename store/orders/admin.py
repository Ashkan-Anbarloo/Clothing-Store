from django.contrib import admin, messages

from .models import Order, OrderItem
from .services import admin_cancel_order


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = (
        "variant", "product_name", "color_name", "size_name", "sku",
        "original_price", "discount_percent", "unit_price", "quantity",
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "recipient_name", "status",
                    "total_price", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("order_number", "user__phone", "recipient_name",
                     "recipient_phone", "tracking_code")
    inlines = [OrderItemInline]
    readonly_fields = (
        "order_number", "user", "status", "total_price", "paid_at",
        "expires_at", "created_at", "updated_at",
    )
    actions = [
        "mark_processing", "mark_shipped", "mark_delivered", "cancel_orders",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    # --- تغییر وضعیت فقط از وضعیت مجاز قبلی ---
    def _move(self, request, queryset, from_status, to_status):
        updated = queryset.filter(status=from_status).update(status=to_status)
        skipped = queryset.count() - updated
        self.message_user(request, f"{updated} سفارش تغییر کرد.")
        if skipped:
            self.message_user(
                request,
                f"{skipped} سفارش در وضعیت مناسب نبود و تغییری نکرد.",
                level=messages.WARNING,
            )

    @admin.action(description="در حال آماده‌سازی (از پرداخت‌شده)")
    def mark_processing(self, request, queryset):
        self._move(request, queryset, Order.Status.PAID, Order.Status.PROCESSING)

    @admin.action(description="ارسال شده (از در حال آماده‌سازی)")
    def mark_shipped(self, request, queryset):
        self._move(request, queryset, Order.Status.PROCESSING, Order.Status.SHIPPED)

    @admin.action(description="تحویل شده (از ارسال شده)")
    def mark_delivered(self, request, queryset):
        self._move(request, queryset, Order.Status.SHIPPED, Order.Status.DELIVERED)

    @admin.action(description="لغو سفارش و برگرداندن موجودی")
    def cancel_orders(self, request, queryset):
        done = sum(1 for pk in queryset.values_list("pk", flat=True)
                   if admin_cancel_order(pk))
        self.message_user(request, f"{done} سفارش لغو شد.")
        skipped = queryset.count() - done
        if skipped:
            self.message_user(
                request,
                f"{skipped} سفارش قابل لغو نبود (فقط در انتظار پرداخت یا پرداخت‌شده).",
                level=messages.WARNING,
            )
