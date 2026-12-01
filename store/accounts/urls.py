from django.urls import path
from .views import SendOTPView, VerifyOTPView , LogoutView , MeView
# from rest_framework_simplejwt.views import TokenRefreshView
from .views import CookieTokenRefreshView


urlpatterns = [
    path("otp/send/", SendOTPView.as_view()),
    path("otp/verify/", VerifyOTPView.as_view()),
    # path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="token_refresh"),
    path("logout/", LogoutView.as_view()),
    path("me/", MeView.as_view()),
]
