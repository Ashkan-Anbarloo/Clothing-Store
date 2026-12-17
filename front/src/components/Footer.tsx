"use client";

import Link from "next/link";

export default function Footer() {
  return (
    <footer className="bg-gray-900 text-gray-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* بخش اصلی */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
          {/* لوگو و توضیحات */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 bg-brand-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">👗</span>
              </div>
              <h3 className="text-base font-bold text-white">فروشگاه لباس</h3>
            </div>
            <p className="text-xs text-gray-400 leading-relaxed">
              بهترین و با کیفیت‌ترین لباس‌های مد روز
            </p>
          </div>

          {/* لینک‌های سریع */}
          <div>
            <h4 className="text-white font-bold mb-3 text-sm">دسترسی سریع</h4>
            <ul className="space-y-1.5">
              <li>
                <Link
                  href="/"
                  className="text-gray-400 hover:text-brand-400 transition-colors text-xs"
                >
                  صفحه اصلی
                </Link>
              </li>
              <li>
                <Link
                  href="/products"
                  className="text-gray-400 hover:text-brand-400 transition-colors text-xs"
                >
                  محصولات
                </Link>
              </li>
              <li>
                <Link
                  href="/about"
                  className="text-gray-400 hover:text-brand-400 transition-colors text-xs"
                >
                  درباره ما
                </Link>
              </li>
              <li>
                <Link
                  href="/contact"
                  className="text-gray-400 hover:text-brand-400 transition-colors text-xs"
                >
                  تماس با ما
                </Link>
              </li>
            </ul>
          </div>

          {/* اطلاعات تماس */}
          <div>
            <h4 className="text-white font-bold mb-3 text-sm">ارتباط با ما</h4>
            <ul className="space-y-1.5 text-xs text-gray-400">
              <li>📧 info@clothing.com</li>
              <li>📞 ۰۲۱-۱۲۳۴۵۶۷۸</li>
              <li>📍 تهران، خیابان انقلاب</li>
            </ul>
            {/* شبکه‌های اجتماعی */}
            <div className="flex gap-2 mt-3">
              <a
                href="#"
                className="w-8 h-8 bg-gray-800 hover:bg-brand-600 rounded-lg flex items-center justify-center transition-colors text-sm"
                aria-label="اینستاگرام"
              >
                📱
              </a>
              <a
                href="#"
                className="w-8 h-8 bg-gray-800 hover:bg-brand-600 rounded-lg flex items-center justify-center transition-colors text-sm"
                aria-label="تلگرام"
              >
                ✈️
              </a>
              <a
                href="#"
                className="w-8 h-8 bg-gray-800 hover:bg-brand-600 rounded-lg flex items-center justify-center transition-colors text-sm"
                aria-label="واتس‌اپ"
              >
                💬
              </a>
            </div>
          </div>
        </div>

        {/* کپی‌رایت */}
        <div className="border-t border-gray-700 pt-4">
          <div className="flex flex-col sm:flex-row justify-between items-center gap-2 text-xs text-gray-400">
            <p>© 2026 فروشگاه لباس. تمام حقوق محفوظ است.</p>
            <div className="flex gap-4">
              <Link
                href="/privacy"
                className="hover:text-brand-400 transition-colors"
              >
                حریم خصوصی
              </Link>
              <Link
                href="/terms"
                className="hover:text-brand-400 transition-colors"
              >
                شرایط استفاده
              </Link>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
