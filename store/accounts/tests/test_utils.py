"""
تست‌های توابع کمکی utils
"""
import pytest

from accounts.utils import normalize_phone


class TestNormalizePhone:
    """تست تابع normalize_phone"""

    def test_standard_format(self):
        """فرمت استاندارد 09xxxxxxxxx"""
        assert normalize_phone("09123456789") == "09123456789"

    def test_with_plus_98(self):
        """فرمت +989xxxxxxxxx"""
        assert normalize_phone("+989123456789") == "09123456789"

    def test_with_0098(self):
        """فرمت 00989xxxxxxxxx"""
        assert normalize_phone("00989123456789") == "09123456789"

    def test_with_98_prefix(self):
        """فرمت 989xxxxxxxxx (12 رقم)"""
        assert normalize_phone("989123456789") == "09123456789"

    def test_without_zero(self):
        """فرمت 9xxxxxxxxx (10 رقم)"""
        assert normalize_phone("9123456789") == "09123456789"

    def test_persian_digits(self):
        """اعداد فارسی"""
        assert normalize_phone("۰۹۱۲۳۴۵۶۷۸۹") == "09123456789"

    def test_arabic_digits(self):
        """اعداد عربی"""
        assert normalize_phone("٠٩١٢٣٤٥٦٧٨٩") == "09123456789"

    def test_mixed_digits(self):
        """ترکیب اعداد فارسی و انگلیسی"""
        assert normalize_phone("۰۹123۴۵۶۷۸۹") == "09123456789"

    def test_with_spaces(self):
        """با فاصله"""
        assert normalize_phone("0912 345 6789") == "09123456789"

    def test_with_dashes(self):
        """با خط فاصله"""
        assert normalize_phone("0912-345-6789") == "09123456789"

    def test_with_parentheses(self):
        """با پرانتز"""
        assert normalize_phone("(0912) 345-6789") == "09123456789"

    def test_complex_format(self):
        """فرمت پیچیده"""
        assert normalize_phone("+98 (912) 345-6789") == "09123456789"

    def test_empty_string(self):
        """رشته خالی"""
        assert normalize_phone("") == ""

    def test_none_value(self):
        """مقدار None"""
        assert normalize_phone(None) == ""

    def test_whitespace_only(self):
        """فقط فضای خالی"""
        assert normalize_phone("   ") == ""

    def test_strip_whitespace(self):
        """حذف فضای خالی اطراف"""
        assert normalize_phone("  09123456789  ") == "09123456789"

    def test_integer_input(self):
        """ورودی عدد صحیح"""
        assert normalize_phone(9123456789) == "09123456789"

    def test_preserves_invalid_format(self):
        """فرمت نامعتبر رو تغییر نمیده (فقط نرمال می‌کنه)"""
        result = normalize_phone("12345")
        assert result == "12345"

    def test_all_persian_complex(self):
        """پیچیده فارسی"""
        assert normalize_phone("۰۰۹۸ ۹۱۲ ۳۴۵ ۶۷۸۹") == "09123456789"

    def test_98_without_zero_10_digits(self):
        """فرمت 98 بدون صفر ولی 11 رقم (نباید تبدیل بشه)"""
        assert normalize_phone("98123456789") == "98123456789"
