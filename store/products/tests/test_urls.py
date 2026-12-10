import pytest
from django.urls import resolve, reverse

from products.views import (
    CategoryListView, ProductListView, ProductDetailView,
    ProductReviewListCreateView, ReviewDetailView,
)


@pytest.mark.parametrize(
    "name,kwargs,expected_view",
    [
        ("category-list", {}, CategoryListView),
        ("product-list", {}, ProductListView),
        ("product-detail", {"slug": "sample"}, ProductDetailView),
        ("product-reviews", {"slug": "sample"}, ProductReviewListCreateView),
        ("review-detail", {"pk": 1}, ReviewDetailView),
    ],
)
def test_named_url_resolves_to_expected_view(name, kwargs, expected_view):
    match = resolve(reverse(name, kwargs=kwargs or None))
    assert match.func.view_class is expected_view
