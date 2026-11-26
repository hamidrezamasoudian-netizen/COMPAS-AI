import os
import time
from playwright.sync_api import sync_playwright

# راهنما: اطلاعات ورود را در سیستم خود به صورت متغیر محیطی تعریف کنید 
# یا در یک فایل .env در همین پوشه قرار دهید.
USERNAME = os.getenv("DARUPAKHSH_USER", "نام_کاربری_شما")
PASSWORD = os.getenv("DARUPAKHSH_PASS", "رمز_عبور_شما")

def run_darupakhsh_automation():
    with sync_playwright() as p:
        # باز کردن مرورگر (حالت غیر مخفی برای اینکه ببینید چه اتفاقی می‌افتد)
        browser = p.chromium.launch(headless=False) 
        context = browser.new_context()
        page = context.new_page()

        print("در حال باز کردن سایت داروپخش...")
        page.goto("https://smartorder.ondpline.com/user/login")

        # پر کردن فرم ورود
        # توجه: انتخابگرها (Selectors) بر اساس ظاهر فعلی سایت هستند
        try:
            print("در حال وارد کردن اطلاعات ورود...")
            # پیدا کردن فیلدها بر اساس متن یا ویژگی‌های رایج
            page.fill('input[name="username"]', USERNAME)
            page.fill('input[name="password"]', PASSWORD)
            
            # کلیک روی دکمه ورود
            page.click('button[type="submit"]')
            
            # انتظار برای لود شدن پنل کاربری
            page.wait_for_timeout(5000)
            
            if "dashboard" in page.url or "panel" in page.url:
                print("✅ ورود موفقیت‌آمیز بود!")
                # در اینجا می‌توان کدهای جستجوی دارو و افزودن به سبد را اضافه کرد
            else:
                print("⚠️ ورود انجام نشد. لطفاً کپچا یا اطلاعات را چک کنید.")
                
        except Exception as e:
            print(f"❌ خطا در اجرای اتوماسیون: {e}")
        
        # باز نگه داشتن مرورگر برای مشاهده نتیجه توسط شما
        print("مرورگر تا ۳۰ ثانیه دیگر بسته می‌شود...")
        time.sleep(30)
        browser.close()

if __name__ == "__main__":
    run_darupakhsh_automation()
