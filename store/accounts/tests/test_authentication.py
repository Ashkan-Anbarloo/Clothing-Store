"""
تست‌های Authentication
"""
import pytest
from django.conf import settings
from rest_framework.test import APIRequestFactory
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.cookies import CookieJWTAuthentication, set_auth_cookies, clear_auth_cookies
from accounts.models import User


@pytest.mark.django_db
class TestCookieJWTAuthentication:
    """تست CookieJWTAuthentication"""

    def setup_method(self):
        self.factory = APIRequestFactory()
        self.auth = CookieJWTAuthentication()

    def test_authenticate_from_header(self, user):
        """احراز هویت از Authorization header"""
        token = RefreshToken.for_user(user).access_token
        request = self.factory.get("/", HTTP_AUTHORIZATION=f"Bearer {token}")

        result = self.auth.authenticate(request)
        assert result is not None
        authenticated_user, validated_token = result
        assert authenticated_user.id == user.id

    def test_authenticate_from_cookie(self, user):
        """احراز هویت از کوکی"""
        token = RefreshToken.for_user(user).access_token
        request = self.factory.get("/")
        request.COOKIES = {settings.AUTH_COOKIE_ACCESS_NAME: str(token)}

        result = self.auth.authenticate(request)
        assert result is not None
        authenticated_user, validated_token = result
        assert authenticated_user.id == user.id

    def test_header_priority_over_cookie(self, user, another_user):
        """اولویت با header است"""
        token1 = RefreshToken.for_user(user).access_token
        token2 = RefreshToken.for_user(another_user).access_token

        request = self.factory.get("/", HTTP_AUTHORIZATION=f"Bearer {token1}")
        request.COOKIES = {settings.AUTH_COOKIE_ACCESS_NAME: str(token2)}

        result = self.auth.authenticate(request)
        authenticated_user, _ = result
        assert authenticated_user.id == user.id  # header برنده شد

    def test_no_token_returns_none(self):
        """بدون توکن، None برمی‌گرده"""
        request = self.factory.get("/")
        result = self.auth.authenticate(request)
        assert result is None

    def test_invalid_token_raises_error(self):
        """توکن نامعتبر خطا می‌ده"""
        from rest_framework_simplejwt.exceptions import InvalidToken

        request = self.factory.get("/")
        request.COOKIES = {settings.AUTH_COOKIE_ACCESS_NAME: "invalid-token"}

        with pytest.raises(InvalidToken):
            self.auth.authenticate(request)


class TestSetAuthCookies:
    """تست set_auth_cookies"""

    def test_set_cookies(self, user, rf):
        """ست کردن کوکی‌ها"""
        from django.http import HttpResponse

        refresh = RefreshToken.for_user(user)
        response = HttpResponse()
        set_auth_cookies(response, str(refresh.access_token), str(refresh))

        assert settings.AUTH_COOKIE_ACCESS_NAME in response.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in response.cookies

    def test_access_cookie_attributes(self, user):
        """ویژگی‌های کوکی access"""
        from django.http import HttpResponse

        refresh = RefreshToken.for_user(user)
        response = HttpResponse()
        set_auth_cookies(response, str(refresh.access_token), str(refresh))

        cookie = response.cookies[settings.AUTH_COOKIE_ACCESS_NAME]
        assert cookie["httponly"] is True
        assert cookie["path"] == "/"
        assert cookie["samesite"] == settings.AUTH_COOKIE_SAMESITE


class TestClearAuthCookies:
    """تست clear_auth_cookies"""

    def test_clear_cookies(self):
        """پاک کردن کوکی‌ها"""
        from django.http import HttpResponse

        response = HttpResponse()
        clear_auth_cookies(response)

        # کوکی‌ها با max_age=0 پاک می‌شن
        assert settings.AUTH_COOKIE_ACCESS_NAME in response.cookies
        assert settings.AUTH_COOKIE_REFRESH_NAME in response.cookies
