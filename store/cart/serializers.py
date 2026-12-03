from rest_framework import serializers

from orders.services import MAX_QUANTITY_PER_ITEM

from .models import Cart, CartItem


# ---------- ورودی ----------

class AddCartItemSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(
        min_value=1, max_value=MAX_QUANTITY_PER_ITEM, default=1
    )


class UpdateCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(
        min_value=1, max_value=MAX_QUANTITY_PER_ITEM
    )


# ---------- خروجی ----------

class CartItemSerializer(serializers.ModelSerializer):
    variant_id = serializers.IntegerField(read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    product_slug = serializers.CharField(source="variant.product.slug", read_only=True)
    color_name = serializers.CharField(source="variant.color.name", read_only=True)
    size_name = serializers.CharField(source="variant.size.name", read_only=True)
    sku = serializers.CharField(source="variant.sku", read_only=True)
    original_price = serializers.IntegerField(source="variant.product.price", read_only=True)
    discount_percent = serializers.IntegerField(
        source="variant.product.discount_percent", read_only=True
    )
    unit_price = serializers.IntegerField(source="variant.product.final_price", read_only=True)
    line_total = serializers.SerializerMethodField()
    stock = serializers.IntegerField(source="variant.stock", read_only=True)
    is_available = serializers.SerializerMethodField()
    warning = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = (
            "id", "variant_id", "product_name", "product_slug",
            "color_name", "size_name", "sku",
            "original_price", "discount_percent", "unit_price",
            "quantity", "line_total", "stock", "is_available", "warning",
        )

    def get_line_total(self, obj):
        return obj.variant.product.final_price * obj.quantity

    def _warning(self, obj):
        variant = obj.variant
        if not (variant.is_active and variant.product.is_active):
            return "این کالا در حال حاضر قابل سفارش نیست."
        if variant.stock < obj.quantity:
            return "موجودی این کالا کمتر از تعداد انتخابی شماست."
        return ""

    def get_warning(self, obj):
        return self._warning(obj)

    def get_is_available(self, obj):
        return not self._warning(obj)


class CartSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()
    total_quantity = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()
    has_issues = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ("id", "items", "total_quantity", "total_price", "has_issues")

    def _items(self, obj):
        # یک بار کوئری و نگه‌داری نتیجه برای فیلدهای دیگر
        if not hasattr(obj, "_cached_items"):
            obj._cached_items = list(
                obj.items.select_related(
                    "variant__product", "variant__color", "variant__size"
                )
            )
        return obj._cached_items

    def get_items(self, obj):
        return CartItemSerializer(self._items(obj), many=True).data

    def get_total_quantity(self, obj):
        return sum(i.quantity for i in self._items(obj))

    def get_total_price(self, obj):
        return sum(i.variant.product.final_price * i.quantity for i in self._items(obj))

    def get_has_issues(self, obj):
        serializer = CartItemSerializer()
        return any(serializer._warning(i) for i in self._items(obj))

