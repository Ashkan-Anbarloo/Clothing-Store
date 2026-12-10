import pytest
from rest_framework.test import APIRequestFactory

from products.models import ProductImage, ProductVariant, Review
from products.serializers import (
    CategorySerializer, ColorSerializer, SizeSerializer,
    ProductVariantSerializer, ProductImageSerializer,
    ProductListSerializer, ProductDetailSerializer, ReviewSerializer,
)


@pytest.mark.django_db
def test_category_serializer_fields(category):
    data = CategorySerializer(category).data
    assert set(data) == {"id", "name", "slug", "parent"}
    assert data["slug"] == category.slug


@pytest.mark.django_db
def test_color_serializer_fields(color):
    data = ColorSerializer(color).data
    assert data["name"] == color.name
    assert data["hex_code"] == color.hex_code


@pytest.mark.django_db
def test_size_serializer_fields(size):
    data = SizeSerializer(size).data
    assert data["name"] == "L"
    assert data["order"] == 1


@pytest.mark.django_db
def test_variant_serializer_nested_read_only_fields(variant):
    data = ProductVariantSerializer(variant).data
    assert data["color"]["name"] == variant.color.name
    assert data["size"]["name"] == variant.size.name
    assert data["in_stock"] is True
    assert "sku" in data


@pytest.mark.django_db
def test_product_image_serializer_returns_relative_url_without_request(product):
    image = ProductImage.objects.create(
        product=product, image="products/sample.jpg"
    )
    data = ProductImageSerializer(image).data
    assert data["image"].endswith("/products/sample.jpg")


@pytest.mark.django_db
def test_product_image_serializer_returns_absolute_url_with_request(product):
    image = ProductImage.objects.create(
        product=product, image="products/sample.jpg"
    )
    request = APIRequestFactory().get("/", HTTP_HOST="testserver")
    data = ProductImageSerializer(
        image, context={"request": request}
    ).data
    assert data["image"].startswith("http://testserver/")


@pytest.mark.django_db
def test_product_list_serializer_calculated_fields(product):
    product.avg_rating = 4.26
    product.reviews_count = 2
    data = ProductListSerializer(product).data
    assert data["final_price"] == 450000
    assert data["has_discount"] is True
    assert data["avg_rating"] == 4.3
    assert data["reviews_count"] == 2


@pytest.mark.django_db
def test_product_list_serializer_without_rating(product):
    data = ProductListSerializer(product).data
    assert data["avg_rating"] is None


@pytest.mark.django_db
def test_product_detail_serializer_includes_variants_and_images(
    product, variant
):
    ProductImage.objects.create(
        product=product, image="products/detail.jpg"
    )
    data = ProductDetailSerializer(product).data
    assert len(data["variants"]) == 1
    assert len(data["images"]) == 1
    assert "description" in data
    assert "created_at" in data


@pytest.mark.django_db
def test_review_serializer_does_not_expose_phone(product, user):
    review = Review.objects.create(
        product=product, user=user, rating=5, comment="عالی"
    )
    data = ReviewSerializer(review).data
    assert data["user_name"] == user.first_name
    assert "phone" not in data
    assert set(data) == {
        "id", "user_name", "rating", "comment", "created_at", "updated_at"
    }


@pytest.mark.django_db
def test_review_serializer_uses_fallback_name(product, user):
    user.first_name = ""
    user.save()
    review = Review.objects.create(product=product, user=user, rating=4)
    assert ReviewSerializer(review).data["user_name"] == "کاربر"
