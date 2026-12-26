# COMPAS-AI: هوش مصنوعی مدیریت داروسازی
این مخزن حاوی مستندات، سناریوهای بازاریابی، حافظه اجرایی و اسکریپت‌های اتوماسیون پروژه COMPAS-AI تحت نظارت دکتر حمیدرضا مسعودیان است.

## اهداف پروژه
- مدیریت هوشمند زنجیره تأمین دارو
- بازاریابی و برندینگ تخصصی داروخانه
- بهینه‌سازی عملیات داخلی داروسازی

## ساختار
- `automation/` — اسکریپت‌های اتوماسیون (داروپخش، رازی، گوگل و نمونه بررسی موجودی)
- `panel.py` و `panel_ui.html` و `run_panel.bat` — پنل محلی برای اجرای اسکریپت‌ها
- `app/` و `tests/` — هسته سرور مرکزی: پایگاه داده سفارش‌ها، تحلیل پیام ویزیتور، جلوگیری از سفارش تکراری، گزارش و آداپتور سایت‌ها
- `memory.md` — حافظه اجرایی و گزارش فازها

## روش ساده (پنل گرافیکی)
روی ویندوز فایل `run_panel.bat` را دوبار کلیک کنید. یک محیط پایتون ساخته می‌شود و پنل در مرورگر باز می‌شود.

در پنل می‌توانید:
- پیش‌نیازها را نصب کنید
- نام کاربری و رمز را ذخیره کنید
- هر اسکریپت را با یک دکمه اجرا یا متوقف کنید
- خروجی را ببینید و Enter یا متن به برنامه بفرستید

روی سیستم‌های دیگر:
```bash
python3 panel.py
```
از اینترنت فقط روی همین کامپیوتر باز است: `http://127.0.0.1:8765`

## هسته سرور مرکزی (فاز ۱)
این بخش پایه سفارش‌گیری از ویزیتورها، جلوگیری از سفارش تکراری و گزارش است. هنوز سفارش خودکار در سایت رازی و داروپخش را انجام نمی‌دهد.

### اجرا
```bash
pip install -r requirements.txt
python -m uvicorn app.server:app --host 127.0.0.1 --port 8787
```
برای محافظت از API، متغیر `COMPAS_API_TOKEN` را تنظیم کنید. آن وقت همه درخواست‌ها باید هدر `X-API-Token` داشته باشند.

### مسیرها
- `GET /health` — بررسی سلامت سرور
- `POST /api/visitor/message` — دریافت پیام ویزیتور: `{"platform": "bale", "chat_id": "100", "name": "علی", "text": "شربت ویتامین ۲ عدد"}`
- `GET /api/orders?status=approved` — فهرست سفارش‌ها
- `GET /api/orders/{id}` — جزئیات سفارش و رویدادها
- `POST /api/orders/{id}/approve` — تأیید سفارش: `{"site": "razi"}`
- `POST /api/orders/{id}/place` — ثبت سفارش در سایت: `{"site": "razi"}` (فعلاً خطای «آماده نیست» می‌دهد)
- `GET /api/reports/summary` — گزارش سفارش‌های تأییدشده، ثبت‌شده و مانده

### تست
```bash
python -m unittest discover -s tests
```

### افزودن سایت جدید
یک فایل در `app/sites/` بسازید که از `SiteAdapter` ارث ببرد و متد `place_order(order)` را پیاده کند. بعد نام آن را در `ADAPTERS` در `app/sites/__init__.py` ثبت کنید.

## نصب دستی (CMD یا ترمینال)
```bash
pip install -r requirements.txt
playwright install chromium
```
برای اسکریپت‌های Selenium، کروم باید نصب باشد. اگر `chromedriver.exe` در پوشه `automation` نباشد، Selenium Manager خودکار آن را پیدا می‌کند.

## تنظیم اطلاعات ورود
رمز عبور را در کد ننویسید. از متغیر محیطی یا فایل `automation/.env` استفاده کنید:

```cmd
set RAZI_USER=نام_کاربری
set RAZI_PASS=رمز_عبور
set DARUPAKHSH_USER=نام_کاربری
set DARUPAKHSH_PASS=رمز_عبور
```

یا یک فایل `automation/.env` بسازید (این فایل در `.gitignore` است):
```
RAZI_USER=نام_کاربری
RAZI_PASS=رمز_عبور
```

## اجرای اسکریپت‌ها
- `python automation/razi_ai_automation.py` — جستجو و اولویت‌بندی دارو در پنل رازی (Playwright)
- `python automation/darupakhsh_login.py` — ورود خودکار به پنل داروپخش (Playwright)
- `python automation/google_automation.py` — باز کردن گوگل‌درایو یا جیمیل در کروم با پروفایل ثابت
- `python automation/darupakhsh_win7.py` و `python automation/pharmacy_automation.py` — باز کردن مرورگر برای ورود دستی (Selenium)
- `python automation/check_medicine.py <url> <medicine_name>` — نمونه بررسی موجودی در یک صفحه وب

جزئیات بیشتر در `automation/README.md` آمده است.
