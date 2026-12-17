import os
import time
from playwright.sync_api import sync_playwright, Error as PlaywrightError

from env_util import load_env_file, require_env

LOGIN_URL = "https://smartorder.ondpline.com/user/login"


def _is_logged_in(page) -> bool:
    """اگر فیلد رمز هنوز دیده شود، ورود کامل نشده است."""
    password_field = page.locator('input[name="password"], input[type="password"]').first
    try:
        return not (password_field.count() > 0 and password_field.is_visible())
    except PlaywrightError:
        return False


def run_darupakhsh_automation():
    load_env_file()
    username = require_env("DARUPAKHSH_USER", "مثلا: set DARUPAKHSH_USER=نام_کاربری یا آن را در automation/.env بنویسید.")
    password = require_env("DARUPAKHSH_PASS", "مثلا: set DARUPAKHSH_PASS=رمز_عبور یا آن را در automation/.env بنویسید.")

    with sync_playwright() as p:
        # باز کردن مرورگر (حالت غیر مخفی برای اینکه ببینید چه اتفاقی می‌افتد)
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        try:
            print("در حال باز کردن سایت داروپخش...")
            page.goto(LOGIN_URL, timeout=120000, wait_until="domcontentloaded")

            # پر کردن فرم ورود
            # توجه: انتخابگرها (Selectors) بر اساس ظاهر فعلی سایت هستند
            print("در حال وارد کردن اطلاعات ورود...")
            username_field = page.locator('input[name="username"]').first
            password_field = page.locator('input[name="password"]').first
            username_field.fill(username, timeout=10000)
            password_field.fill(password, timeout=5000)
            page.locator('button[type="submit"]').first.click(timeout=5000)

            # انتظار برای لود شدن پنل کاربری
            page.wait_for_timeout(5000)

            if _is_logged_in(page):
                print("✅ ورود موفقیت‌آمیز بود!")
                # در اینجا می‌توان کدهای جستجوی دارو و افزودن به سبد را اضافه کرد
            else:
                print("⚠️ ورود انجام نشد. لطفاً کپچا یا اطلاعات را چک کنید.")

        except Exception as e:
            print(f"❌ خطا در اجرای اتوماسیون: {e}")
        finally:
            # باز نگه داشتن مرورگر تا زمانی که کاربر Enter بزند
            print("برای بستن مرورگر Enter بزنید...")
            try:
                input()
            except Exception:
                time.sleep(30)
            browser.close()


if __name__ == "__main__":
    run_darupakhsh_automation()
