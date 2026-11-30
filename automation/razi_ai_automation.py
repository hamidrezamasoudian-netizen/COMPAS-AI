"""
COMPAS-AI - اتوماسیون هوشمند شرکت پخش رازی (my.razico.ir)
نسخه: 1.0 | تاریخ: ۱۴۰۴/۰۹/۰۹

قابلیت‌های هوش مصنوعی ساده:
- اولویت‌بندی هوشمند دارو بر اساس اهمیت بالینی و زنجیره سرد
- هشدار کمبود موجودی و پیشنهاد سفارش
- ثبت لاگ عملیات برای حافظه اجرایی پروژه
- آماده برای اتصال به مدل زبانی (LLM) در آینده

پیش‌نیازها:
    pip install playwright
    playwright install chromium

تنظیم متغیرهای محیطی (توصیه می‌شود):
    set RAZI_USER=نام_کاربری
    set RAZI_PASS=رمز_عبور
"""

import os
import time
import json
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# ==================== تنظیمات ====================
RAZI_URL = "https://my.razico.ir/"
USERNAME = os.getenv("RAZI_USER", "نام_کاربری_شما")
PASSWORD = os.getenv("RAZI_PASS", "رمز_عبور_شما")

# مسیر لاگ‌ها (نسبت به پوشه automation)
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

# ==================== انتخابگرها (باید بعد از بازرسی صفحه تنظیم شوند) ====================
# این مقادیر را پس از باز کردن صفحه با DevTools (F12) به‌روز کنید
SELECTORS = {
    "username": 'input[name="username"], input[type="text"], input[placeholder*="کاربر"], #username',
    "password": 'input[name="password"], input[type="password"], #password',
    "login_button": 'button[type="submit"], button:has-text("ورود"), input[type="submit"]',
    "search_box": 'input[type="search"], input[placeholder*="جستجو"], #search',
    "search_button": 'button:has-text("جستجو"), button[type="submit"]',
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

    # وضعیت موجودی (بر اساس متن صفحه)
    if any(w in stock_lower for w in ["ناموجود", "موجود نیست", "صفر", "out of stock"]):
        score += 25
        reasons.append("کمبود موجودی جدی")
    elif any(w in stock_lower for w in ["کم", "محدود", "low"]):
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


# ==================== اتوماسیون اصلی ====================
def run_razi_ai_automation(headless: bool = False, medicines_to_check: list = None):
    """
    اجرای کامل اتوماسیون هوشمند رازی.

    پارامترها:
        headless: اجرا بدون نمایش مرورگر
        medicines_to_check: لیست نام داروهایی که باید بررسی شوند
    """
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
            try:
                # پر کردن فیلدها (انتخابگرها ممکن است نیاز به تنظیم داشته باشند)
                page.fill(SELECTORS["username"], USERNAME, timeout=10000)
                page.fill(SELECTORS["password"], PASSWORD, timeout=5000)
                page.click(SELECTORS["login_button"], timeout=5000)
                page.wait_for_timeout(5000)

                # بررسی موفقیت ورود
                current_url = page.url.lower()
                if any(x in current_url for x in ["dashboard", "panel", "home", "main", "index"]):
                    print("✅ ورود موفقیت‌آمیز بود!")
                    log_action("login_success", {"url": page.url})
                else:
                    print("⚠️ ورود ممکن است کامل نشده باشد (کپچا یا انتخابگر اشتباه).")
                    print("   مرورگر را باز نگه می‌داریم تا شما دستی وارد شوید.")
                    log_action("login_partial", {"url": page.url})
                    input("   بعد از ورود دستی، Enter بزنید تا ادامه دهیم...")

            except PlaywrightTimeout:
                print("⚠️ انتخابگرهای ورود پیدا نشدند.")
                print("   لطفاً دستی وارد شوید و سپس Enter بزنید.")
                log_action("login_manual_required")
                input("   بعد از ورود دستی، Enter بزنید...")

            # ---------- ۳. بررسی هوشمند داروها ----------
            print("\n🧠 شروع بررسی هوشمند داروها...")
            results = []

            for med in medicines_to_check:
                print(f"\n--- بررسی: {med} ---")
                try:
                    # تلاش برای جستجو (اگر فیلد جستجو وجود داشته باشد)
                    search_found = False
                    for sel in SELECTORS["search_box"].split(", "):
                        try:
                            if page.locator(sel).count() > 0:
                                page.fill(sel, med, timeout=3000)
                                page.keyboard.press("Enter")
                                page.wait_for_timeout(2500)
                                search_found = True
                                break
                        except Exception:
                            continue

                    if not search_found:
                        print("   ℹ️ فیلد جستجو پیدا نشد. فقط امتیازدهی روی نام انجام می‌شود.")

                    # استخراج متن صفحه برای تحلیل موجودی
                    page_text = page.inner_text("body")[:3000]  # محدود برای سرعت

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
            if not headless:
                input("Enter برای بستن...")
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
