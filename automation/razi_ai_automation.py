"""
COMPAS-AI - اتوماسیون هوشمند شرکت پخش رازی (my.razico.ir)
نسخه: 1.1 | تاریخ: ۱۴۰۴/۰۹/۱۰

قابلیت‌های هوش مصنوعی ساده:
- اولویت‌بندی هوشمند دارو بر اساس اهمیت بالینی و زنجیره سرد
- هشدار کمبود موجودی و پیشنهاد سفارش
- ثبت لاگ عملیات برای حافظه اجرایی پروژه

پیش‌نیازها:
    pip install -r requirements.txt
    playwright install chromium

تنظیم متغیرهای محیطی (توصیه می‌شود):
    RAZI_USER=نام_کاربری
    RAZI_PASS=رمز_عبور

یا این دو مقدار را در فایل automation/.env بنویسید.
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout, Error as PlaywrightError

from env_util import load_env_file, require_env

# ==================== تنظیمات ====================
RAZI_URL = "https://my.razico.ir/"

# مسیر لاگ‌ها (نسبت به پوشه automation)
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

# ==================== انتخابگرها (باید بعد از بازرسی صفحه تنظیم شوند) ====================
# این مقادیر را پس از باز کردن صفحه با DevTools (F12) به‌روز کنید.
# هر انتخابگر به صورت یک لیست است. اولین انتخابگر موجود استفاده می‌شود.
SELECTORS = {
    "username": [
        'input[name="username"]',
        '#username',
        'input[placeholder*="کاربر"]',
        'input[type="text"]',
    ],
    "password": [
        'input[name="password"]',
        '#password',
        'input[type="password"]',
    ],
    "login_button": [
        'button[type="submit"]',
        'button:has-text("ورود")',
        'input[type="submit"]',
    ],
    "search_box": [
        'input[type="search"]',
        'input[placeholder*="جستجو"]',
        '#search',
    ],
    # ناحیه نتایج جستجو. اگر سایت شما ساختار دیگری دارد، آن را اینجا اضافه کنید.
    "results_area": [
        'main',
        '#content',
        '.content',
        'table',
    ],
}

# ==================== لایه هوش مصنوعی ساده ====================
# لیست داروهای اولویت‌دار و حساس به دما (قابل گسترش)
CRITICAL_DRUGS = [
    "انسولین", "insulin", "ساکسندا", "saxenda", "ملی‌تاید", "melitide",
    "واکسن", "vaccine", "آنتی‌بیوتیک", "آموکسی", "سفازولین",
]

COLD_CHAIN_KEYWORDS = [
    "یخچالی", "سردخانه", "زنجیره سرد", "cold", "refrigerated",
    "انسولین", "واکسن", "آمپول لاغری", "saxenda", "ozempic",
]

# عبارت‌های موجودی. «کم» و «صفر» فقط به صورت کلمه کامل بررسی می‌شوند
# تا با کلمه‌هایی مثل «کمک» یا «صفرا» اشتباه نشوند.
OUT_OF_STOCK_TERMS = ["ناموجود", "موجود نیست", "out of stock"]
LOW_STOCK_PATTERNS = [r"(?<!\w)کم(?!\w)", r"(?<!\w)محدود(?!\w)", r"(?<!\w)صفر(?!\w)", r"(?<!\w)low(?!\w)"]


def has_low_stock(text_lower: str) -> bool:
    return any(re.search(pattern, text_lower) for pattern in LOW_STOCK_PATTERNS)


def ai_priority_score(medicine_name: str, stock_text: str = "") -> dict:
    """
    امتیازدهی هوشمند به دارو بر اساس اهمیت و وضعیت موجودی.
    بازمی‌گرداند: {score, priority, reasons, recommendation}
    """
    name_lower = medicine_name.lower()
    stock_lower = stock_text.lower()
    score = 50  # پایه
    reasons = []

    # اولویت بالینی
    for drug in CRITICAL_DRUGS:
        if drug.lower() in name_lower:
            score += 30
            reasons.append(f"داروی حیاتی/اولویت‌دار ({drug})")
            break

    # زنجیره سرد
    for kw in COLD_CHAIN_KEYWORDS:
        if kw.lower() in name_lower or kw.lower() in stock_lower:
            score += 20
            reasons.append("نیازمند زنجیره سرد / نگهداری یخچالی")
            break

    # وضعیت موجودی (بر اساس متن ناحیه نتایج)
    if any(w in stock_lower for w in OUT_OF_STOCK_TERMS):
        score += 25
        reasons.append("کمبود موجودی جدی")
    elif has_low_stock(stock_lower):
        score += 15
        reasons.append("موجودی محدود")

    # تعیین سطح اولویت
    if score >= 90:
        priority = "بحرانی 🔴"
        recommendation = "سفارش فوری و بررسی جایگزین"
    elif score >= 70:
        priority = "بالا 🟠"
        recommendation = "سفارش در اولویت اول"
    elif score >= 50:
        priority = "متوسط 🟡"
        recommendation = "بررسی و سفارش در صورت نیاز"
    else:
        priority = "عادی 🟢"
        recommendation = "پیگیری معمولی"

    return {
        "score": min(score, 100),
        "priority": priority,
        "reasons": reasons or ["بدون نکته خاص"],
        "recommendation": recommendation,
    }


def log_action(action: str, details: dict = None):
    """ثبت لاگ عملیات برای حافظه اجرایی COMPAS-AI"""
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action": action,
        "details": details or {},
    }
    log_file = LOG_DIR / f"razi_{datetime.now().strftime('%Y%m%d')}.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    print(f"📝 لاگ ثبت شد: {action}")


def _fill_first_matching(page, selector_list, value: str, timeout_ms: int = 10000) -> bool:
    """اولین انتخابگر موجود را پر می‌کند. در صورت نبودن هیچ‌کدام False برمی‌گرداند."""
    for selector in selector_list:
        locator = page.locator(selector).first
        try:
            if locator.count() > 0 and locator.is_visible():
                locator.fill(value, timeout=timeout_ms)
                return True
        except PlaywrightError:
            continue
    return False


def _click_first_matching(page, selector_list, timeout_ms: int = 5000) -> bool:
    for selector in selector_list:
        locator = page.locator(selector).first
        try:
            if locator.count() > 0 and locator.is_visible():
                locator.click(timeout=timeout_ms)
                return True
        except PlaywrightError:
            continue
    return False


def _password_field_visible(page) -> bool:
    """اگر فرم رمز هنوز دیده شود، یعنی ورود کامل نشده است."""
    for selector in SELECTORS["password"]:
        locator = page.locator(selector).first
        try:
            if locator.count() > 0 and locator.is_visible():
                return True
        except PlaywrightError:
            continue
    return False


def _get_results_text(page, limit: int = 3000) -> str:
    """متن ناحیه نتایج را برمی‌گرداند. اگر ناحیه شناخته‌شده نبود، از کل صفحه استفاده می‌کند."""
    for selector in SELECTORS["results_area"]:
        locator = page.locator(selector).first
        try:
            if locator.count() > 0:
                text = locator.inner_text(timeout=5000).strip()
                if text:
                    return text[:limit]
        except PlaywrightError:
            continue
    try:
        return page.inner_text("body")[:limit]
    except PlaywrightError:
        return ""


def run_razi_ai_automation(headless: bool = False, medicines_to_check: list = None):
    """
    اجرای کامل اتوماسیون هوشمند رازی.

    پارامترها:
        headless: اجرا بدون نمایش مرورگر
        medicines_to_check: لیست نام داروهایی که باید بررسی شوند
    """
    load_env_file()
    username = require_env("RAZI_USER", "مثلا: set RAZI_USER=نام_کاربری یا آن را در automation/.env بنویسید.")
    password = require_env("RAZI_PASS", "مثلا: set RAZI_PASS=رمز_عبور یا آن را در automation/.env بنویسید.")

    if medicines_to_check is None:
        medicines_to_check = ["ملی‌تاید", "ساکسندا", "انسولین"]

    print("=" * 55)
    print("🚀 COMPAS-AI | اتوماسیون هوشمند شرکت پخش رازی")
    print("=" * 55)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            locale="fa-IR",
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()

        try:
            # ---------- ۱. باز کردن سایت ----------
            print("\n🌐 در حال اتصال به my.razico.ir ...")
            page.goto(RAZI_URL, timeout=120000, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)
            print("✅ صفحه بارگذاری شد.")

            # ---------- ۲. ورود ----------
            print("\n🔐 تلاش برای ورود...")
            user_filled = _fill_first_matching(page, SELECTORS["username"], username)
            pass_filled = _fill_first_matching(page, SELECTORS["password"], password, timeout_ms=5000)

            if user_filled and pass_filled and _click_first_matching(page, SELECTORS["login_button"]):
                page.wait_for_timeout(5000)
                if _password_field_visible(page):
                    print("⚠️ ورود ممکن است کامل نشده باشد (کپچا یا انتخابگر اشتباه).")
                    log_action("login_partial", {"url": page.url})
                    if headless:
                        raise PlaywrightTimeout("Login did not complete in headless mode.")
                    input("   بعد از ورود دستی، Enter بزنید تا ادامه دهیم...")
                else:
                    print("✅ ورود موفقیت‌آمیز بود!")
                    log_action("login_success", {"url": page.url})
            else:
                print("⚠️ فیلدهای ورود پیدا نشدند.")
                log_action("login_manual_required", {"url": page.url})
                if headless:
                    raise PlaywrightTimeout("Login form not found in headless mode.")
                input("   لطفاً دستی وارد شوید و سپس Enter بزنید...")

            # ---------- ۳. بررسی هوشمند داروها ----------
            print("\n🧠 شروع بررسی هوشمند داروها...")
            results = []

            for med in medicines_to_check:
                print(f"\n--- بررسی: {med} ---")
                try:
                    # تلاش برای جستجو (اگر فیلد جستجو وجود داشته باشد)
                    if _fill_first_matching(page, SELECTORS["search_box"], med, timeout_ms=3000):
                        page.keyboard.press("Enter")
                        page.wait_for_timeout(2500)
                    else:
                        print("   ℹ️ فیلد جستجو پیدا نشد. فقط امتیازدهی روی نام انجام می‌شود.")

                    # استخراج متن ناحیه نتایج برای تحلیل موجودی
                    page_text = _get_results_text(page)

                    # لایه AI
                    ai_result = ai_priority_score(med, page_text)
                    results.append({"medicine": med, **ai_result})

                    print(f"   امتیاز: {ai_result['score']}/100")
                    print(f"   اولویت: {ai_result['priority']}")
                    print(f"   دلایل: {', '.join(ai_result['reasons'])}")
                    print(f"   پیشنهاد: {ai_result['recommendation']}")

                except Exception as e:
                    print(f"   ❌ خطا در بررسی {med}: {e}")
                    results.append({"medicine": med, "error": str(e)})

            # ---------- ۴. خلاصه و ذخیره ----------
            print("\n" + "=" * 55)
            print("📊 خلاصه نتایج هوشمند:")
            for r in results:
                if "error" not in r:
                    print(f"  • {r['medicine']}: {r['priority']} (امتیاز {r['score']}) → {r['recommendation']}")

            log_action("ai_check_completed", {"results": results})
            print(f"\n✅ عملیات تکمیل شد. لاگ‌ها در پوشه: {LOG_DIR}")

            # نگه داشتن مرورگر برای مشاهده
            if not headless:
                print("\nمرورگر تا ۳۰ ثانیه باز می‌ماند (یا Enter بزنید)...")
                try:
                    page.wait_for_timeout(30000)
                except Exception:
                    pass

        except Exception as e:
            print(f"\n❌ خطای کلی: {e}")
            log_action("error", {"message": str(e)})
        finally:
            browser.close()
            print("\n👋 مرورگر بسته شد.")


if __name__ == "__main__":
    # لیست داروهای مورد نظر خود را اینجا تغییر دهید
    my_medicines = [
        "ملی‌تاید",
        "ساکسندا",
        "انسولین رگولار",
        "آموکسی‌سیلین",
    ]

    run_razi_ai_automation(
        headless=False,          # True = بدون نمایش مرورگر
        medicines_to_check=my_medicines
    )
