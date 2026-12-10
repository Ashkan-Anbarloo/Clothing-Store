import pytest
from django.urls import reverse
from rest_framework import status
from products.models import Product, ProductVariant, Review


def url(name, **kwargs):
    return reverse(name, kwargs=kwargs or None)


@pytest.mark.django_db
def test_category_list_only_returns_active_categories(api_client, category, inactive_category):
    response = api_client.get(url("category-list"))
    assert response.status_code == status.HTTP_200_OK
    rows = response.data["results"] if isinstance(response.data, dict) and "results" in response.data else response.data
    slugs = [item["slug"] for item in rows]
    assert category.slug in slugs
    assert inactive_category.slug not in slugs


@pytest.mark.django_db
def test_product_list_hides_inactive_product(api_client, product, inactive_product):
    response = api_client.get(url("product-list"))
    assert response.status_code == 200
    rows = response.data.get("results", response.data)
    slugs = [row["slug"] for row in rows]
    assert product.slug in slugs
    assert inactive_product.slug not in slugs


@pytest.mark.django_db
def test_product_list_search(api_client, product):
    response = api_client.get(url("product-list"), {"search": "تی‌شرت"})
    assert response.status_code == 200
    assert product.slug in [x["slug"] for x in response.data["results"]]


@pytest.mark.django_db
def test_product_list_category_filter(api_client, product, category):
    response = api_client.get(url("product-list"), {"category": category.slug})
    assert response.status_code == 200
    assert all(x["slug"] == product.slug for x in response.data["results"])


@pytest.mark.django_db
def test_product_list_price_range(api_client, product, category):
    Product.objects.create(category=category, name="گران", slug="expensive", price=900000)
    response = api_client.get(url("product-list"), {"min_price": 400000, "max_price": 600000})
    assert response.status_code == 200
    assert [x["slug"] for x in response.data["results"]] == [product.slug]


@pytest.mark.django_db
def test_product_list_discounted_filter(api_client, product, category):
    Product.objects.create(category=category, name="بدون تخفیف", slug="no-discount", price=1000)
    response = api_client.get(url("product-list"), {"discounted": "true"})
    assert response.status_code == 200
    assert [x["slug"] for x in response.data["results"]] == [product.slug]


@pytest.mark.django_db
def test_product_list_variant_filters_apply_to_same_variant(
    api_client, product, variant, second_color, second_size
):
    # رنگ مشکی روی L موجود است؛ سفید روی XL ناموجود است.
    ProductVariant.objects.create(
        product=product, color=second_color, size=second_size,
        stock=0, sku="WHITE-XL"
    )
    response = api_client.get(url("product-list"), {
        "color": second_color.id, "size": variant.size_id, "in_stock": "true"
    })
    assert response.status_code == 200
    assert product.slug not in [x["slug"] for x in response.data["results"]]


@pytest.mark.django_db
def test_product_list_pagination_page_size(api_client, category):
    for i in range(15):
        Product.objects.create(
            category=category, name=f"کالا {i}", slug=f"item-{i}", price=1000
        )
    response = api_client.get(url("product-list"), {"page_size": 100})
    assert response.status_code == 200
    assert len(response.data["results"]) == 15
    assert response.data["count"] == 15


@pytest.mark.django_db
def test_product_detail_returns_active_product(api_client, product, variant):
    response = api_client.get(url("product-detail", slug=product.slug))
    assert response.status_code == 200
    assert response.data["slug"] == product.slug
    assert len(response.data["variants"]) == 1


@pytest.mark.django_db
def test_product_detail_returns_404_for_missing_or_inactive_product(api_client, product):
    response = api_client.get(url("product-detail", slug="not-found"))
    assert response.status_code == 404
    product.is_active = False
    product.save()
    response = api_client.get(url("product-detail", slug=product.slug))
    assert response.status_code == 404


@pytest.mark.django_db
def test_review_list_is_public(api_client, product, user):
    Review.objects.create(product=product, user=user, rating=5, comment="خوب")
    response = api_client.get(url("product-reviews", slug=product.slug))
    assert response.status_code == 200
    assert len(response.data) == 1


@pytest.mark.django_db
def test_anonymous_user_cannot_create_review(api_client, product):
    response = api_client.post(
        url("product-reviews", slug=product.slug),
        {"rating": 5, "comment": "عالی"}, format="json"
    )
    assert response.status_code == 401 or response.status_code == 403


@pytest.mark.django_db
def test_verified_user_can_create_review(api_client, product, user):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        url("product-reviews", slug=product.slug),
        {"rating": 5, "comment": "عالی"}, format="json"
    )
    assert response.status_code == 201
    assert Review.objects.filter(product=product, user=user).exists()


@pytest.mark.django_db
def test_user_cannot_create_duplicate_review(api_client, product, user):
    Review.objects.create(product=product, user=user, rating=4)
    api_client.force_authenticate(user=user)
    response = api_client.post(
        url("product-reviews", slug=product.slug),
        {"rating": 5}, format="json"
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_user_can_update_own_review(api_client, product, user):
    review = Review.objects.create(product=product, user=user, rating=3)
    api_client.force_authenticate(user=user)
    response = api_client.patch(
        url("review-detail", pk=review.pk),
        {"rating": 5, "comment": "به‌روزرسانی"}, format="json"
    )
    assert response.status_code == 200
    review.refresh_from_db()
    assert review.rating == 5


@pytest.mark.django_db
def test_user_cannot_update_another_users_review(api_client, product, user, other_user):
    review = Review.objects.create(product=product, user=user, rating=3)
    api_client.force_authenticate(user=other_user)
    response = api_client.patch(
        url("review-detail", pk=review.pk), {"rating": 1}, format="json"
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_user_can_delete_own_review(api_client, product, user):
    review = Review.objects.create(product=product, user=user, rating=3)
    api_client.force_authenticate(user=user)
    response = api_client.delete(url("review-detail", pk=review.pk))
    assert response.status_code == 204
    assert not Review.objects.filter(pk=review.pk).exists()
