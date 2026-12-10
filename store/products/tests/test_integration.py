import pytest
from django.urls import reverse
from rest_framework import status

from products.models import Product, ProductVariant, ProductImage, Review


@pytest.mark.django_db
def test_catalog_to_product_detail_flow(api_client, product, variant, color, size):
    listing = api_client.get(reverse("product-list"))
    assert listing.status_code == 200
    assert product.slug in [item["slug"] for item in listing.data["results"]]

    detail = api_client.get(reverse("product-detail", kwargs={"slug": product.slug}))
    assert detail.status_code == 200
    assert detail.data["variants"][0]["color"]["id"] == color.id
    assert detail.data["variants"][0]["size"]["id"] == size.id


@pytest.mark.django_db
def test_review_creation_then_product_rating_aggregation(
    api_client, product, user, other_user
):
    api_client.force_authenticate(user=user)
    first = api_client.post(
        reverse("product-reviews", kwargs={"slug": product.slug}),
        {"rating": 4, "comment": "خوب"}, format="json"
    )
    assert first.status_code == status.HTTP_201_CREATED

    api_client.force_authenticate(user=other_user)
    second = api_client.post(
        reverse("product-reviews", kwargs={"slug": product.slug}),
        {"rating": 5, "comment": "عالی"}, format="json"
    )
    assert second.status_code == status.HTTP_201_CREATED

    listing = api_client.get(reverse("product-list"))
    item = next(x for x in listing.data["results"] if x["slug"] == product.slug)
    assert item["avg_rating"] == 4.5
    assert item["reviews_count"] == 2


@pytest.mark.django_db
def test_variant_filter_and_stock_are_consistent(
    api_client, product, variant, second_color, second_size
):
    ProductVariant.objects.create(
        product=product, color=second_color, size=second_size,
        stock=0, sku="OUT-OF-STOCK"
    )
    response = api_client.get(reverse("product-list"), {
        "color": variant.color_id, "size": variant.size_id, "in_stock": "true"
    })
    assert response.status_code == 200
    assert product.slug in [x["slug"] for x in response.data["results"]]


@pytest.mark.django_db
def test_review_owner_update_and_delete_lifecycle(
    api_client, product, user, other_user
):
    review = Review.objects.create(product=product, user=user, rating=3)

    api_client.force_authenticate(user=other_user)
    forbidden = api_client.patch(
        reverse("review-detail", kwargs={"pk": review.pk}),
        {"rating": 1}, format="json"
    )
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN

    api_client.force_authenticate(user=user)
    updated = api_client.patch(
        reverse("review-detail", kwargs={"pk": review.pk}),
        {"rating": 5}, format="json"
    )
    assert updated.status_code == status.HTTP_200_OK

    deleted = api_client.delete(
        reverse("review-detail", kwargs={"pk": review.pk})
    )
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    assert not Review.objects.filter(pk=review.pk).exists()


@pytest.mark.django_db
def test_product_deactivation_removes_it_from_catalog_and_detail(
    api_client, product
):
    product.is_active = False
    product.save()

    listing = api_client.get(reverse("product-list"))
    assert product.slug not in [x["slug"] for x in listing.data["results"]]

    detail = api_client.get(
        reverse("product-detail", kwargs={"slug": product.slug})
    )
    assert detail.status_code == status.HTTP_404_NOT_FOUND
