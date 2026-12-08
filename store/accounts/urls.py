from django.urls import path
from .views import SendOTPView, VerifyOTPView , LogoutView , MeView , CookieTokenRefreshView

app_name = "accounts"

urlpatterns = [
    path("otp/send/", SendOTPView.as_view(), name="send-otp"),
    path("otp/verify/", VerifyOTPView.as_view(), name="verify-otp"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
]
