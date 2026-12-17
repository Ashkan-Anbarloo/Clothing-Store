import Layout from "@/src/components/Layout";
import Button from "@/src/components/Button";
import Card from "@/src/components/Card";

export default function Home() {
  const products = [
    {
      id: 1,
      title: "تی‌شرت مشکی",
      description: "تی‌شرت پنبه‌ای با کیفیت بالا",
      price: "۲۵۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400",
    },
    {
      id: 2,
      title: "شلوار جین",
      description: "شلوار جین با دوام و راحت",
      price: "۳۵۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1542272604-787c3835535d?w=400",
    },
    {
      id: 3,
      title: "پیراهن سفید",
      description: "پیراهن کتان خالص",
      price: "۴۰۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1596399514826-b22a4a01b745?w=400",
    },
    {
      id: 4,
      title: "کت چرم",
      description: "کت چرم طبیعی و باکیفیت",
      price: "۸۵۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=400",
    },
    {
      id: 5,
      title: "کفش اسپرت",
      description: "کفش راحتی برای پیاده‌روی",
      price: "۴۵۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1549298916-b41d501d3772?w=400",
    },
    {
      id: 6,
      title: "هودی خاکستری",
      description: "هودی گرم و راحت",
      price: "۳۲۰,۰۰۰",
      image: "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400",
    },
  ];

  return (
    <Layout>
      {/* Hero Section */}
      <section className="bg-gradient-to-l from-brand-600 to-brand-800 text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
          <div className="text-center">
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              خوش آمدید به فروشگاه لباس 👗
            </h1>
            <p className="text-xl md:text-2xl mb-8 text-brand-50">
              بهترین و با کیفیت‌ترین لباس‌های مد روز را از ما بخرید
            </p>
            <div className="flex gap-4 justify-center flex-wrap">
              <Button size="lg" variant="secondary">
                مشاهده محصولات
              </Button>
              <Button size="lg" variant="primary">
                تماس با ما
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-16 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center mb-12">
            چرا ما را انتخاب کنید؟
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <Card padding="lg">
              <div className="text-center">
                <div className="text-5xl mb-4">🚚</div>
                <h3 className="text-xl font-bold mb-2">ارسال رایگان</h3>
                <p className="text-gray-600">
                  برای خریدهای بالای ۵۰۰ هزار تومان ارسال رایگان
                </p>
              </div>
            </Card>

            <Card padding="lg">
              <div className="text-center">
                <div className="text-5xl mb-4">✅</div>
                <h3 className="text-xl font-bold mb-2">کیفیت تضمینی</h3>
                <p className="text-gray-600">
                  تمام محصولات ما دارای گارانتی اصالت و کیفیت هستند
                </p>
              </div>
            </Card>

            <Card padding="lg">
              <div className="text-center">
                <div className="text-5xl mb-4">🔄</div>
                <h3 className="text-xl font-bold mb-2">بازگشت آسان</h3>
                <p className="text-gray-600">
                  امکان بازگشت کالا تا ۷ روز پس از خرید
                </p>
              </div>
            </Card>
          </div>
        </div>
      </section>

      {/* Products Section */}
      <section className="py-16 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center mb-12">
            <h2 className="text-3xl font-bold">محصولات جدید</h2>
            <Button variant="secondary">مشاهده همه</Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {products.map((product) => (
              <Card key={product.id} title={product.title} image={product.image}>
                <p className="text-gray-600 mb-4 text-sm">
                  {product.description}
                </p>
                <div className="flex items-center justify-between">
                  <span className="text-2xl font-bold text-brand-600">
                    {product.price} تومان
                  </span>
                  <Button size="sm" variant="primary">
                    خرید
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-16 bg-brand-600 text-white">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl font-bold mb-4">
            عضو خانواده ما شوید! 🎉
          </h2>
          <p className="text-xl mb-8 text-brand-50">
            با عضویت در خبرنامه ما، از جدیدترین محصولات و تخفیف‌های ویژه باخبر شوید
          </p>
          <div className="flex gap-2 max-w-md mx-auto">
            <input
              type="email"
              placeholder="ایمیل خود را وارد کنید"
              className="flex-1 px-4 py-3 rounded-lg text-gray-900 focus:outline-none focus:ring-2 focus:ring-brand-300"
            />
            <Button variant="secondary" size="lg">
              عضویت
            </Button>
          </div>
        </div>
      </section>
    </Layout>
  );
}
