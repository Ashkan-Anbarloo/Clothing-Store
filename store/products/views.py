from decimal import Decimal, InvalidOperation

from rest_framework import filters, generics

from .models import Category, Product
from .pagination import ProductPagination
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


def _to_bool(value):
    return str(value).lower() in ("1", "true", "yes")


def _to_decimal(value):
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError):
        return None


class CategoryListView(generics.ListAPIView):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(is_active=True)


class ProductListView(generics.ListAPIView):
    serializer_class = ProductListSerializer
    pagination_class = ProductPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        params = self.request.query_params
        queryset = Product.objects.filter(
            is_active=True, category__is_active=True,
        ).select_related("category")

        # دسته: ?category=slug
        category_slug = params.get("category")
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        # بازه قیمت پایه: ?min_price=100000&max_price=500000
        min_price = _to_decimal(params.get("min_price"))
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        max_price = _to_decimal(params.get("max_price"))
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)

        # فقط تخفیف‌دار: ?discounted=true
        if _to_bool(params.get("discounted", "")):
            queryset = queryset.filter(discount_percent__gt=0)

        # رنگ، سایز و موجودی باید روی یک variant باشند، پس در یک filter می‌آیند
        variant_filters = {"variants__is_active": True}
        color_id = params.get("color")
        if color_id:
            variant_filters["variants__color_id"] = color_id
        size_id = params.get("size")
        if size_id:
            variant_filters["variants__size_id"] = size_id
        if _to_bool(params.get("in_stock", "")):
            variant_filters["variants__stock__gt"] = 0

        if len(variant_filters) > 1:
            queryset = queryset.filter(**variant_filters).distinct()

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .prefetch_related("variants__color", "variants__size", "images__color")
        )
