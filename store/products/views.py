from decimal import Decimal, InvalidOperation

from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated

from accounts.permissions import IsVerifiedUser

from .models import Category, Product, ProductVariant, Review
from .pagination import ProductPagination
from .permissions import IsReviewOwner
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ReviewSerializer,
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
    ordering_fields = ["price", "created_at", "avg_rating"]
    ordering = ["-created_at"]

    def get_queryset(self):
        params = self.request.query_params
        queryset = (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .annotate(
                avg_rating=Avg("reviews__rating"),
                reviews_count=Count("reviews", distinct=True),
            )
        )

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

        # رنگ، سایز و موجودی باید روی یک variant باشند
        variant_filters = {"is_active": True}
        color_id = params.get("color")
        if color_id:
            variant_filters["color_id"] = color_id
        size_id = params.get("size")
        if size_id:
            variant_filters["size_id"] = size_id
        if _to_bool(params.get("in_stock", "")):
            variant_filters["stock__gt"] = 0

        if len(variant_filters) > 1:
            matching = ProductVariant.objects.filter(**variant_filters).values("product_id")
            queryset = queryset.filter(id__in=matching)

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .prefetch_related("variants__color", "variants__size", "images__color")
            .annotate(
                avg_rating=Avg("reviews__rating"),
                reviews_count=Count("reviews", distinct=True),
            )
        )

# ثبت نظر
class ProductReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsVerifiedUser()]
        return [AllowAny()]

    def get_product(self):
        return get_object_or_404(Product, slug=self.kwargs["slug"], is_active=True)

    def get_queryset(self):
        return Review.objects.filter(product=self.get_product()).select_related("user")

    def perform_create(self, serializer):
        product = self.get_product()
        if Review.objects.filter(product=product, user=self.request.user).exists():
            raise ValidationError({"detail": "شما قبلاً برای این محصول نظر ثبت کرده‌اید."})
        serializer.save(product=product, user=self.request.user)



class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated, IsVerifiedUser, IsReviewOwner]
    queryset = Review.objects.select_related("user")
