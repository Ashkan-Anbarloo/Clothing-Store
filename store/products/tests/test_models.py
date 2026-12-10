import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from products.models import (
    Category, Color, Size, Product, ProductVariant, ProductImage, Review
)


@pytest.mark.django_db
class TestCategoryModel:
    def test_string_without_parent(self, category):
        assert str(category) == category.name

    def test_string_with_parent(self, category):
        child = Category.objects.create(
            name="تی‌شرت", slug="tshirts", parent=category
        )
        assert str(child) == f"{category} / {child.name}"

    def test_parent_protects_category_from_deletion(self, category):
        Category.objects.create(name="فرزند", slug="child", parent=category)
        with pytest.raises(Exception):
            category.delete()


@pytest.mark.django_db
class TestColorAndSizeModels:
    def test_color_string(self, color):
        assert str(color) == color.name

    @pytest.mark.parametrize("hex_code", ["#000000", "#aBc123", "#FFFFFF"])
    def test_valid_hex_color(self, color, hex_code):
        color.hex_code = hex_code
        color.full_clean()

    @pytest.mark.parametrize("hex_code", ["000000", "#FFF", "#GGGGGG", "red"])
    def test_invalid_hex_color(self, color, hex_code):
        color.hex_code = hex_code
        with pytest.raises(ValidationError):
            color.full_clean()

    def test_size_string_and_ordering(self, db):
        large = Size.objects.create(name="L", order=2)
        small = Size.objects.create(name="S", order=1)
        assert str(large) == "L"
        assert list(Size.objects.all()) == [small, large]


@pytest.mark.django_db
class TestProductModel:
    def test_string(self, product):
        assert str(product) == product.name

    def test_discount_properties(self, product):
        assert product.has_discount is True
        assert product.final_price == 450000

    def test_no_discount(self, product):
        product.discount_percent = 0
        assert product.has_discount is False
        assert product.final_price == product.price

    def test_full_discount(self, product):
        product.discount_percent = 100
        assert product.final_price == 0

    def test_discount_over_100_fails_validation(self, product):
        product.discount_percent = 101
        with pytest.raises(ValidationError):
            product.full_clean()


@pytest.mark.django_db
class TestProductVariantModel:
    def test_string_and_stock_property(self, variant):
        assert str(variant) == f"{variant.product} - {variant.color} - {variant.size}"
        assert variant.in_stock is True

    def test_zero_stock_is_not_in_stock(self, variant):
        variant.stock = 0
        assert variant.in_stock is False

    def test_product_color_size_combination_is_unique(
        self, product, color, size, variant
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            ProductVariant.objects.create(
                product=product, color=color, size=size, sku="DUPLICATE-SKU"
            )

    def test_sku_is_unique(self, product, color, size, second_size):
        ProductVariant.objects.create(
            product=product, color=color, size=size, sku="UNIQUE-SKU"
        )
        with pytest.raises(IntegrityError), transaction.atomic():
            ProductVariant.objects.create(
                product=product, color=color, size=second_size, sku="UNIQUE-SKU"
            )


@pytest.mark.django_db
class TestProductImageModel:
    def test_string(self, product):
        image = ProductImage.objects.create(
            product=product, image="products/test.jpg"
        )
        assert str(image) == f"تصویر {product}"

    def test_color_must_exist_in_product_variants(
        self, product, second_color
    ):
        image = ProductImage(
            product=product, color=second_color, image="products/test.jpg"
        )
        with pytest.raises(ValidationError):
            image.full_clean()

    def test_color_used_by_variant_is_valid(self, product, variant, color):
        image = ProductImage(
            product=product, color=color, image="products/test.jpg"
        )
        image.full_clean()

    def test_only_one_main_image_per_product(self, product):
        ProductImage.objects.create(
            product=product, image="products/one.jpg", is_main=True
        )
        with pytest.raises(IntegrityError), transaction.atomic():
            ProductImage.objects.create(
                product=product, image="products/two.jpg", is_main=True
            )


@pytest.mark.django_db
class TestReviewModel:
    def test_string(self, product, user):
        review = Review.objects.create(product=product, user=user, rating=5)
        assert str(review) == f"{user} - {product} (5)"

    def test_one_review_per_user_per_product(self, product, user):
        Review.objects.create(product=product, user=user, rating=4)
        with pytest.raises(IntegrityError), transaction.atomic():
            Review.objects.create(product=product, user=user, rating=5)

    @pytest.mark.parametrize("rating", [0, 6])
    def test_rating_out_of_range_fails_validation(self, product, user, rating):
        review = Review(product=product, user=user, rating=rating)
        with pytest.raises(ValidationError):
            review.full_clean()
