from django.urls import path

from .views import CategoryListView, ProductDetailView, ProductListView , ProductReviewListCreateView , ReviewDetailView

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("", ProductListView.as_view(), name="product-list"),
    path("<str:slug>/reviews/", ProductReviewListCreateView.as_view(), name="product-reviews"),
    path("reviews/<int:pk>/", ReviewDetailView.as_view(), name="review-detail"),
    path("<str:slug>/", ProductDetailView.as_view(), name="product-detail"),
]
