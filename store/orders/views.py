from django.shortcuts import render
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsVerifiedUser

from .models import Order
from .serializers import (
    CreateOrderSerializer,
    OrderDetailSerializer,
    OrderListSerializer,
)
from .services import OrderError, cancel_order, create_order


class OrderPermissionMixin:
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def get_queryset(self):
        # فقط سفارش‌های خود کاربر
        return (
            Order.objects.filter(user=self.request.user)
            .prefetch_related("items")
        )


class OrderListCreateView(OrderPermissionMixin, generics.ListAPIView):
    serializer_class = OrderListSerializer

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        items, shipping = serializer.get_items_and_shipping()

        try:
            order = create_order(request.user, items, shipping)
        except OrderError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            OrderDetailSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(OrderPermissionMixin, generics.RetrieveAPIView):
    serializer_class = OrderDetailSerializer


class OrderCancelView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def post(self, request, pk):
        # اگر سفارش مال کاربر نباشد 404
        get_object_or_404(Order, pk=pk, user=request.user)
        try:
            order = cancel_order(pk, request.user)
        except OrderError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderDetailSerializer(order).data)

