from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsVerifiedUser
from orders.serializers import CreateOrderSerializer, OrderDetailSerializer
from orders.services import OrderError, create_order

from .serializers import (
    AddCartItemSerializer,
    CartSerializer,
    UpdateCartItemSerializer,
)
from .services import (
    CartError,
    add_item,
    clear_cart,
    get_cart,
    remove_item,
    update_item,
)


class CartPermissionMixin:
    permission_classes = [IsAuthenticated, IsVerifiedUser]


def _error(message):
    return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)


class CartView(CartPermissionMixin, APIView):
    # GET: نمایش سبد | DELETE: خالی کردن کل سبد
    def get(self, request):
        cart = get_cart(request.user)
        return Response(CartSerializer(cart).data)

    def delete(self, request):
        clear_cart(request.user)
        cart = get_cart(request.user)
        return Response(CartSerializer(cart).data)


class CartItemListView(CartPermissionMixin, APIView):
    # POST: افزودن کالا به سبد
    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            add_item(request.user, data["variant_id"], data["quantity"])
        except CartError as e:
            return _error(str(e))

        cart = get_cart(request.user)
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)


class CartItemDetailView(CartPermissionMixin, APIView):
    # PATCH: تغییر تعداد | DELETE: حذف آیتم
    def patch(self, request, pk):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            update_item(request.user, pk, serializer.validated_data["quantity"])
        except CartError as e:
            return _error(str(e))

        cart = get_cart(request.user)
        return Response(CartSerializer(cart).data)

    def delete(self, request, pk):
        try:
            remove_item(request.user, pk)
        except CartError as e:
            return _error(str(e))

        cart = get_cart(request.user)
        return Response(CartSerializer(cart).data)


class CartCheckoutView(CartPermissionMixin, APIView):
    # POST: تبدیل سبد به سفارش (آیتم‌ها از سبد، آدرس از بدنه‌ی درخواست)
    def post(self, request):
        cart = get_cart(request.user)
        cart_items = list(cart.items.select_related("variant"))
        if not cart_items:
            return _error("سبد خرید خالی است.")

        # آیتم‌ها از سبد می‌آیند؛ بقیه‌ی فیلدها با همان قوانین سفارش بررسی می‌شوند
        payload = {
            **request.data,
            "items": [
                {"variant_id": i.variant_id, "quantity": i.quantity}
                for i in cart_items
            ],
        }
        serializer = CreateOrderSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        items, shipping = serializer.get_items_and_shipping()

        try:
            # ساخت سفارش و خالی کردن سبد باید با هم انجام شوند
            with transaction.atomic():
                order = create_order(request.user, items, shipping)
                clear_cart(request.user)
        except OrderError as e:
            return _error(str(e))

        return Response(
            OrderDetailSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )
