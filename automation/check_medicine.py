import requests
from bs4 import BeautifulSoup

def check_stock(url, medicine_name):
    """
    یک تابع نمونه برای بررسی موجودی دارو در یک سایت فروشگاهی.
    این کد باید بر اساس ساختار سایت هدف شخصی‌سازی شود.
    """
    print(f"در حال بررسی موجودی: {medicine_name}...")
    try:
        response = requests.get(url, timeout=10)
        if medicine_name in response.text:
            # این بخش بر اساس هر سایت متفاوت است
            print(f"✅ نتیجه: دارو در سایت مشاهده شد.")
        else:
            print(f"❌ نتیجه: دارو یافت نشد یا ناموجود است.")
    except Exception as e:
        print(f"⚠️ خطا در برقراری ارتباط: {e}")

if __name__ == "__main__":
    # مثال: بررسی یک داروی فرضی
    test_url = "https://example-pharmacy.com/search?q=melitide"
    check_stock(test_url, "MeliTide")
