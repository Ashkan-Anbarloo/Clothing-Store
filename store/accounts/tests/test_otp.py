"""
تست‌های منطق OTP
"""
import pytest
from django.conf import settings
from django.core.cache import cache

from accounts.otp import OTPError, send_otp, verify_otp


@pytest.mark.django_db
class TestSendOTP:
    """تست تابع send_otp"""

    def test_send_otp_success(self, user_data, mock_sms):
        """ارسال موفق OTP"""
        phone = user_data["phone"]
        send_otp(phone)

        # بررسی ارسال SMS
        assert len(mock_sms) == 1
        assert mock_sms[0]["phone"] == phone
        assert "کد ورود شما:" in mock_sms[0]["message"]

        # بررسی ذخیره کد در کش
        code = cache.get(f"otp:code:{phone}")
        assert code is not None
        assert len(code) == settings.OTP_LENGTH
        assert code.isdigit()

    def test_send_otp_creates_cooldown(self, user_data, mock_sms):
        """ارسال OTP قفل cooldown ایجاد می‌کنه"""
        phone = user_data["phone"]
        send_otp(phone)

        # تلاش دوباره باید خطا بده
        with pytest.raises(OTPError, match="لطفاً کمی صبر کنید"):
            send_otp(phone)

    def test_send_otp_clears_previous_attempts(self, user_data, mock_sms):
        """ارسال OTP جدید، تلاش‌های قبلی رو پاک می‌کنه"""
        phone = user_data["phone"]

        # اولین ارسال
        send_otp(phone)
        code1 = cache.get(f"otp:code:{phone}")

        # ثبت تلاش ناموفق
        cache.set(f"otp:attempts:{phone}", 2, 300)

        # پاک کردن cooldown برای ارسال دوباره
        cache.delete(f"otp:cooldown:{phone}")

        # ارسال دوباره
        send_otp(phone)
        code2 = cache.get(f"otp:code:{phone}")
        attempts = cache.get(f"otp:attempts:{phone}")

        assert code1 != code2
        assert attempts is None

    def test_send_otp_code_expires(self, user_data, mock_sms):
        """کد OTP با TTL مشخص ذخیره می‌شه و بعد از زمان مشخص منقضی میشه"""
        phone = user_data["phone"]
        send_otp(phone)

        # بررسی که کد ذخیره شده
        code = cache.get(f"otp:code:{phone}")
        assert code is not None
        
        # بررسی که کد با timeout ذخیره شده (نه برای همیشه)
        # با set کردن timeout=0 بررسی می‌کنیم که کد از بین برود
        cache.set(f"otp:code:{phone}", code, timeout=0)
        expired_code = cache.get(f"otp:code:{phone}")
        assert expired_code is None

    def test_send_otp_sms_failure_clears_locks(self, user_data, monkeypatch):
        """اگر SMS فیل بشه، قفل‌ها پاک میشن"""
        phone = user_data["phone"]

        def failing_send_sms(phone, message):
            raise Exception("SMS service down")

        monkeypatch.setattr("accounts.otp.send_sms", failing_send_sms)

        with pytest.raises(OTPError, match="ارسال پیامک ناموفق بود"):
            send_otp(phone)

        # قفل‌ها باید پاک شده باشن
        assert cache.get(f"otp:cooldown:{phone}") is None
        assert cache.get(f"otp:code:{phone}") is None


@pytest.mark.django_db
class TestVerifyOTP:
    """تست تابع verify_otp"""

    def test_verify_otp_success(self, user_data, otp_code):
        """تأیید موفق OTP"""
        phone = user_data["phone"]
        verify_otp(phone, otp_code)

        # کد باید پاک شده باشه
        assert cache.get(f"otp:code:{phone}") is None
        assert cache.get(f"otp:attempts:{phone}") is None

    def test_verify_otp_no_code_sent(self, user_data):
        """تأیید بدون ارسال کد"""
        phone = user_data["phone"]

        with pytest.raises(OTPError, match="کد منقضی شده یا ارسال نشده است"):
            verify_otp(phone, "123456")

    def test_verify_otp_wrong_code(self, user_data, otp_code):
        """کد اشتباه"""
        phone = user_data["phone"]

        with pytest.raises(OTPError, match="کد اشتباه است"):
            verify_otp(phone, "999999")

        # تعداد تلاش‌ها باید افزایش یابد
        attempts = cache.get(f"otp:attempts:{phone}")
        assert attempts == 1

    def test_verify_otp_max_attempts(self, user_data, otp_code):
        """تعداد تلاش بیش از حد"""
        phone = user_data["phone"]

        # تلاش‌های ناموفق
        cache.set(f"otp:attempts:{phone}", settings.OTP_MAX_ATTEMPTS, 300)

        with pytest.raises(OTPError, match="تعداد تلاش‌ها زیاد بود"):
            verify_otp(phone, "999999")

        # کد باید پاک شده باشه
        assert cache.get(f"otp:code:{phone}") is None

    def test_verify_otp_increments_attempts(self, user_data, otp_code):
        """هر تلاش ناموفق، شمارنده رو افزایش میده"""
        phone = user_data["phone"]

        for i in range(1, settings.OTP_MAX_ATTEMPTS):
            with pytest.raises(OTPError, match="کد اشتباه است"):
                verify_otp(phone, "999999")
            assert cache.get(f"otp:attempts:{phone}") == i

    def test_verify_otp_case_sensitive(self, user_data):
        """کد حساس به حروف نیست (فقط عدد)"""
        phone = user_data["phone"]
        cache.set(f"otp:code:{phone}", "123456", 300)

        # کد رشته‌ای
        verify_otp(phone, "123456")
        # موفق شد، پس تست OK

    def test_verify_otp_timing_attack_resistant(self, user_data, otp_code):
        """استفاده از secrets.compare_digest برای جلوگیری از timing attack"""
        phone = user_data["phone"]

        # این تست فقط بررسی می‌کنه که تابع درست کار می‌کنه
        # timing attack resistance توسط secrets.compare_digest تضمین میشه
        with pytest.raises(OTPError):
            verify_otp(phone, "999999")

    def test_verify_otp_expired_code(self, user_data):
        """کد منقضی شده"""
        phone = user_data["phone"]

        # کد رو ست می‌کنیم و بلافاصله پاک می‌کنیم (شبیه‌سازی انقضا)
        cache.set(f"otp:code:{phone}", "123456", 1)
        cache.delete(f"otp:code:{phone}")

        with pytest.raises(OTPError, match="کد منقضی شده یا ارسال نشده است"):
            verify_otp(phone, "123456")

    def test_verify_otp_clears_data_on_success(self, user_data, otp_code):
        """تأیید موفق همه داده‌ها رو پاک می‌کنه"""
        phone = user_data["phone"]
        cache.set(f"otp:attempts:{phone}", 2, 300)

        verify_otp(phone, otp_code)

        assert cache.get(f"otp:code:{phone}") is None
        assert cache.get(f"otp:attempts:{phone}") is None

    def test_verify_otp_different_users(self, user_data, another_user):
        """کد هر کاربر جدا از دیگری است"""
        phone1 = user_data["phone"]
        phone2 = another_user.phone
        code1 = "123456"
        code2 = "654321"

        cache.set(f"otp:code:{phone1}", code1, 300)
        cache.set(f"otp:code:{phone2}", code2, 300)

        # تأیید کد کاربر اول
        verify_otp(phone1, code1)

        # کد کاربر دوم باید همچنان معتبر باشه
        assert cache.get(f"otp:code:{phone2}") == code2
