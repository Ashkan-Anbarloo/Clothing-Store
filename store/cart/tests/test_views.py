"""
تست‌های API views سبد خرید
"""
import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from cart.models import Cart, CartItem
from cart.services import get_cart


@pytest.mark.django_db
class TestGetCartAPIView:
    """تست GET /api/cart/"""

    def test_get_cart_authenticated(self, authenticated_client, user):
        """دریافت سبد توسط کاربر authenticated"""
        url = reverse("cart")
        
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert "items" in response.data
        assert "total_price" in response.data
        assert "total_quantity" in response.data

    def test_get_cart_unauthenticated(self, client):
        """کاربر غیر authenticated نمی‌تواند سبد را ببیند"""
        url = reverse("cart")
        
        response = client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_cart_unverified_user(self, unverified_client):
        """کاربر unverified نمی‌تواند سبد را ببیند"""
        url = reverse("cart")
        
        response = unverified_client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_cart_with_items(self, authenticated_client, cart_with_items):
        """دریافت سبد با آیتم‌ها"""
        url = reverse("cart")
        
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["items"]) == 2
        assert response.data["total_quantity"] == 7  # 3 + 4

    def test_get_cart_creates_if_not_exists(self, authenticated_client, user):
        """اگر سبد وجود نداشته باشد، ایجاد می‌شود"""
        # اطمینان از عدم وجود سبد
        Cart.objects.filter(user=user).delete()
        
        url = reverse("cart")
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert Cart.objects.filter(user=user).exists()

    def test_get_cart_response_structure(self, authenticated_client, cart_with_items):
        """ساختار پاسخ صحیح است"""
        url = reverse("cart")
        
        response = authenticated_client.get(url)
        
        assert "items" in response.data
        assert "total_price" in response.data
        assert "total_quantity" in response.data
        assert "has_issues" in response.data
        
        # ساختار هر آیتم
        item = response.data["items"][0]
        assert "id" in item
        assert "quantity" in item
        # assert "product" in item
        assert "product_name" in item



@pytest.mark.django_db
class TestAddCartItemAPIView:
    """تست POST /api/cart/items/"""

    def test_add_item_success(self, authenticated_client, variant):
        """افزودن آیتم به سبد"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 3}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert len(response.data["items"]) == 1
        assert response.data["items"][0]["quantity"] == 3

    def test_add_item_default_quantity(self, authenticated_client, variant):
        """اگر quantity ارسال نشود، پیش‌فرض 1 است"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["items"][0]["quantity"] == 1

    def test_add_item_unauthenticated(self, client, variant):
        """کاربر غیر authenticated نمی‌تواند آیتم اضافه کند"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 2}
        
        response = client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_add_item_unverified_user(self, unverified_client, variant):
        """کاربر unverified نمی‌تواند آیتم اضافه کند"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 2}
        
        response = unverified_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_add_item_invalid_variant_id(self, authenticated_client):
        """variant_id نامعتبر"""
        url = reverse("cart-items")
        data = {"variant_id": 99999, "quantity": 2}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_invalid_quantity_zero(self, authenticated_client, variant):
        """quantity نمی‌تواند 0 باشد"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 0}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_invalid_quantity_negative(self, authenticated_client, variant):
        """quantity نمی‌تواند منفی باشد"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": -5}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_exceeds_max_quantity(self, authenticated_client, variant):
        """quantity بیش از حد مجاز"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 1000}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_inactive_variant(self, authenticated_client, variant_inactive):
        """نمی‌توان variant غیرفعال اضافه کرد"""
        url = reverse("cart-items")
        data = {"variant_id": variant_inactive.id, "quantity": 1}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_out_of_stock(self, authenticated_client, variant_out_of_stock):
        """نمی‌توان variant ناموجود اضافه کرد"""
        url = reverse("cart-items")
        data = {"variant_id": variant_out_of_stock.id, "quantity": 1}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_existing_item_increases_quantity(self, authenticated_client, cart_item):
        """افزودن آیتم موجود، تعداد را افزایش می‌دهد"""
        url = reverse("cart-items")
        data = {"variant_id": cart_item.variant.id, "quantity": 2}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        cart_item.refresh_from_db()
        assert cart_item.quantity == 5  # 3 + 2

    def test_add_item_missing_variant_id(self, authenticated_client):
        """variant_id الزامی است"""
        url = reverse("cart-items")
        data = {"quantity": 2}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_item_response_structure(self, authenticated_client, variant):
        """ساختار پاسخ صحیح است"""
        url = reverse("cart-items")
        data = {"variant_id": variant.id, "quantity": 2}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert "items" in response.data
        assert "total_price" in response.data


@pytest.mark.django_db
class TestUpdateCartItemAPIView:
    """تست PATCH /api/cart/items/<pk>/"""

    def test_update_item_success(self, authenticated_client, cart_item):
        """به‌روزرسانی تعداد آیتم"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 10}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_200_OK
        cart_item.refresh_from_db()
        assert cart_item.quantity == 10

    def test_update_item_unauthenticated(self, client, cart_item):
        """کاربر غیر authenticated نمی‌تواند آیتم را به‌روز کند"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 5}
        
        response = client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_update_item_unverified_user(self, unverified_client, cart_item):
        """کاربر unverified نمی‌تواند آیتم را به‌روز کند"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 5}
        
        response = unverified_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_update_item_wrong_user(self, authenticated_client, user2, variant):
        """کاربر نمی‌تواند آیتم سبد کاربر دیگر را به‌روز کند"""
        cart2 = get_cart(user2)
        item2 = CartItem.objects.create(cart=cart2, variant=variant, quantity=5)
        
        url = reverse("cart-item-detail", kwargs={"pk": item2.id})
        data = {"quantity": 2}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_nonexistent(self, authenticated_client):
        """آیتم موجود نیست"""
        url = reverse("cart-item-detail", kwargs={"pk": 99999})
        data = {"quantity": 5}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_invalid_quantity_zero(self, authenticated_client, cart_item):
        """quantity نمی‌تواند 0 باشد"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 0}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_exceeds_max_quantity(self, authenticated_client, cart_item):
        """quantity بیش از حد مجاز"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 1000}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_insufficient_stock(self, authenticated_client, user, variant_low_stock):
        """quantity بیش از موجودی"""
        cart = get_cart(user)
        item = CartItem.objects.create(cart=cart, variant=variant_low_stock, quantity=1)
        
        url = reverse("cart-item-detail", kwargs={"pk": item.id})
        data = {"quantity": 100}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_missing_quantity(self, authenticated_client, cart_item):
        """quantity الزامی است"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_update_item_decrease_quantity(self, authenticated_client, cart_item):
        """کاهش تعداد آیتم"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        data = {"quantity": 1}
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_200_OK
        cart_item.refresh_from_db()
        assert cart_item.quantity == 1


@pytest.mark.django_db
class TestRemoveCartItemAPIView:
    """تست DELETE /api/cart/items/<pk>/"""

    def test_remove_item_success(self, authenticated_client, cart_item):
        """حذف آیتم از سبد"""
        item_id = cart_item.id
        url = reverse("cart-item-detail", kwargs={"pk": item_id})
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert not CartItem.objects.filter(id=item_id).exists()

    def test_remove_item_unauthenticated(self, client, cart_item):
        """کاربر غیر authenticated نمی‌تواند آیتم حذف کند"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_remove_item_unverified_user(self, unverified_client, cart_item):
        """کاربر unverified نمی‌تواند آیتم حذف کند"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        
        response = unverified_client.delete(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_remove_item_wrong_user(self, authenticated_client, user2, variant):
        """کاربر نمی‌تواند آیتم سبد کاربر دیگر را حذف کند"""
        cart2 = get_cart(user2)
        item2 = CartItem.objects.create(cart=cart2, variant=variant, quantity=5)
        
        url = reverse("cart-item-detail", kwargs={"pk": item2.id})
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_remove_item_nonexistent(self, authenticated_client):
        """آیتم موجود نیست"""
        url = reverse("cart-item-detail", kwargs={"pk": 99999})
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_remove_one_of_multiple_items(self, authenticated_client, cart_with_items):
        """حذف یک آیتم از چند آیتم"""
        cart = cart_with_items
        item1 = cart.items.first()
        
        url = reverse("cart-item-detail", kwargs={"pk": item1.id})
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert cart.items.count() == 1

    def test_remove_item_response_contains_updated_cart(self, authenticated_client, cart_item):
        """پاسخ حذف شامل سبد به‌روز شده است"""
        url = reverse("cart-item-detail", kwargs={"pk": cart_item.id})
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert "items" in response.data
        assert len(response.data["items"]) == 0


@pytest.mark.django_db
class TestClearCartAPIView:
    """تست DELETE /api/cart/"""

    def test_clear_cart_success(self, authenticated_client, cart_with_items):
        """خالی کردن سبد"""
        url = reverse("cart")
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert cart_with_items.items.count() == 0
        assert len(response.data["items"]) == 0

    def test_clear_empty_cart(self, authenticated_client, cart):
        """خالی کردن سبد خالی"""
        url = reverse("cart")
        
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK

    def test_clear_cart_unauthenticated(self, client):
        """کاربر غیر authenticated نمی‌تواند سبد را خالی کند"""
        url = reverse("cart")
        
        response = client.delete(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_clear_cart_unverified_user(self, unverified_client):
        """کاربر unverified نمی‌تواند سبد را خالی کند"""
        url = reverse("cart")
        
        response = unverified_client.delete(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestCartAPIPermissions:
    """تست permissions برای همه endpoint ها"""

    def test_all_endpoints_require_authentication(self, client, cart_item):
        """همه endpoint ها نیاز به authentication دارند"""
        endpoints = [
            ("cart", "get", {}),
            ("cart", "delete", {}),
            ("cart-items", "post", {"data": {"variant_id": 1, "quantity": 1}}),
            ("cart-item-detail", "patch", {"kwargs": {"pk": cart_item.id}, "data": {"quantity": 2}}),
            ("cart-item-detail", "delete", {"kwargs": {"pk": cart_item.id}}),
        ]
        
        for url_name, method, params in endpoints:
            kwargs = params.get("kwargs", {})
            url = reverse(url_name, kwargs=kwargs) if kwargs else reverse(url_name)
            
            if method == "get":
                response = client.get(url)
            elif method == "post":
                response = client.post(url, params.get("data", {}), format="json")
            elif method == "patch":
                response = client.patch(url, params.get("data", {}), format="json")
            elif method == "delete":
                response = client.delete(url)
            
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_all_endpoints_require_verified_user(self, unverified_client, cart_item):
        """همه endpoint ها نیاز به verified user دارند"""
        endpoints = [
            ("cart", "get", {}),
            ("cart", "delete", {}),
            ("cart-items", "post", {"data": {"variant_id": 1, "quantity": 1}}),
            ("cart-item-detail", "patch", {"kwargs": {"pk": cart_item.id}, "data": {"quantity": 2}}),
            ("cart-item-detail", "delete", {"kwargs": {"pk": cart_item.id}}),
        ]
        
        for url_name, method, params in endpoints:
            kwargs = params.get("kwargs", {})
            url = reverse(url_name, kwargs=kwargs) if kwargs else reverse(url_name)
            
            if method == "get":
                response = unverified_client.get(url)
            elif method == "post":
                response = unverified_client.post(url, params.get("data", {}), format="json")
            elif method == "patch":
                response = unverified_client.patch(url, params.get("data", {}), format="json")
            elif method == "delete":
                response = unverified_client.delete(url)
            
            assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestCartAPIIntegration:
    """تست‌های یکپارچه workflow های سبد خرید"""

    def test_full_cart_workflow(self, authenticated_client, variant, variant_low_stock):
        """workflow کامل: دریافت، افزودن، به‌روز، حذف، خالی کردن"""
        # 1. دریافت سبد خالی
        url = reverse("cart")
        response = authenticated_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["items"]) == 0
        
        # 2. افزودن آیتم اول
        url = reverse("cart-items")
        response = authenticated_client.post(url, {"variant_id": variant.id, "quantity": 2}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert len(response.data["items"]) == 1
        
        # 3. افزودن آیتم دوم
        response = authenticated_client.post(url, {"variant_id": variant_low_stock.id, "quantity": 1}, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        assert len(response.data["items"]) == 2
        
        # 4. به‌روز کردن آیتم اول
        item_id = response.data["items"][0]["id"]
        url = reverse("cart-item-detail", kwargs={"pk": item_id})
        response = authenticated_client.patch(url, {"quantity": 5}, format="json")
        assert response.status_code == status.HTTP_200_OK
        
        # 5. حذف آیتم دوم
        item_id = response.data["items"][1]["id"]
        url = reverse("cart-item-detail", kwargs={"pk": item_id})
        response = authenticated_client.delete(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["items"]) == 1
        
        # 6. خالی کردن سبد
        url = reverse("cart")
        response = authenticated_client.delete(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["items"]) == 0

    def test_cart_isolation_between_users(self, authenticated_client, authenticated_client2, variant):
        """سبدهای کاربران از هم جدا هستند"""
        # کاربر اول آیتم اضافه می‌کند
        url = reverse("cart-items")
        authenticated_client.post(url, {"variant_id": variant.id, "quantity": 3}, format="json")
        
        # کاربر دوم سبد خالی دارد
        url = reverse("cart")
        response = authenticated_client2.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["items"]) == 0
        
        # کاربر دوم آیتم اضافه می‌کند
        url = reverse("cart-items")
        authenticated_client2.post(url, {"variant_id": variant.id, "quantity": 2}, format="json")
        
        # کاربر اول همچنان 3 عدد دارد
        url = reverse("cart")
        response = authenticated_client.get(url)
        assert response.data["items"][0]["quantity"] == 3
        
        # کاربر دوم 2 عدد دارد
        response = authenticated_client2.get(url)
        assert response.data["items"][0]["quantity"] == 2
