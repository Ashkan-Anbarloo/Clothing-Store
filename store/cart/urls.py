from django.urls import path

from .views import (
    CartCheckoutView,
    CartItemDetailView,
    CartItemListView,
    CartView,
)

urlpatterns = [
    path("", CartView.as_view(), name="cart"),
    path("items/", CartItemListView.as_view(), name="cart-items"),
    path("items/<int:pk>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("checkout/", CartCheckoutView.as_view(), name="cart-checkout"),
]
