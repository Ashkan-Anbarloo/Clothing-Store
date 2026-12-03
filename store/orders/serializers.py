import re

from rest_framework import serializers

from accounts.utils import normalize_phone

from .models import Order, OrderItem
from .services import MAX_QUANTITY_PER_ITEM

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
MAX_ITEMS_PER_ORDER = 50


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = (
            "id", "variant", "product_name", "color_name", "size_name",
            "sku", "original_price", "discount_percent", "unit_price",
            "quantity", "line_total",
        )
        read_only_fields = fields


class OrderListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )
    items_count = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            "id", "order_number", "status", "status_display",
            "total_price", "items_count", "expires_at", "created_at",
        )
        read_only_fields = fields

    def get_items_count(self, obj):
        # از prefetch_related("items") در view استفاده می‌کند
        return sum(item.quantity for item in obj.items.all())


class OrderDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = (
            "id", "order_number", "status", "status_display", "total_price",
            "expires_at", "paid_at", "tracking_code",
            "recipient_name", "recipient_phone", "province", "city",
            "address", "postal_code", "created_at", "items",
        )
        read_only_fields = fields


class CreateOrderItemSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(
        min_value=1, max_value=MAX_QUANTITY_PER_ITEM
    )


class CreateOrderSerializer(serializers.Serializer):
    items = CreateOrderItemSerializer(many=True, allow_empty=False)
    recipient_name = serializers.CharField(max_length=100)
    recipient_phone = serializers.CharField()
    province = serializers.CharField(max_length=50)
    city = serializers.CharField(max_length=50)
    address = serializers.CharField()
    postal_code = serializers.CharField()

    def validate_recipient_phone(self, value):
        value = normalize_phone(value)
        if not re.fullmatch(r"09\d{9}", value):
            raise serializers.ValidationError("شماره موبایل معتبر نیست.")
        return value

    def validate_postal_code(self, value):
        value = value.strip().translate(_DIGITS)
        if not re.fullmatch(r"\d{10}", value):
            raise serializers.ValidationError("کد پستی باید ۱۰ رقم باشد.")
        return value

    def validate_items(self, items):
        if len(items) > MAX_ITEMS_PER_ORDER:
            raise serializers.ValidationError("تعداد آیتم‌ها زیاد است.")
        return items

    def get_items_and_shipping(self):
        """داده‌ی تمیز را به فرمت مورد نیاز create_order تبدیل می‌کند."""
        data = self.validated_data
        items = [(i["variant_id"], i["quantity"]) for i in data["items"]]
        shipping = {k: v for k, v in data.items() if k != "items"}
        return items, shipping


