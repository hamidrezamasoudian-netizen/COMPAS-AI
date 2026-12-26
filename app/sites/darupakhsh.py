"""آداپتور سفارش سایت داروپخش (smartorder.ondpline.com).

مرحله ورود در automation/darupakhsh_login.py تست شده است.
مرحله جستجوی دارو، افزودن به سبد و ثبت سفارش هنوز پیاده‌سازی نشده و
باید با دیدن صفحه واقعی سفارش، انتخابگرها را در SELECTORS پر کرد.
"""

from .base import SiteAdapter, SiteNotConfiguredError

LOGIN_URL = "https://smartorder.ondpline.com/user/login"

SELECTORS = {
    "username": 'input[name="username"]',
    "password": 'input[name="password"]',
    "submit": 'button[type="submit"]',
    # این‌ها بعد از دیدن صفحه سفارش باید پر شوند:
    "search_input": "",
    "search_button": "",
    "add_to_cart_button": "",
    "cart_button": "",
    "final_submit_button": "",
}


class DaruPakhshAdapter(SiteAdapter):
    name = "darupakhsh"

    def place_order(self, order: dict) -> dict:
        missing = [key for key, value in SELECTORS.items() if not value]
        if missing:
            raise SiteNotConfiguredError(
                "سفارش خودکار داروپخش هنوز آماده نیست. انتخابگرهای لازم: "
                + ", ".join(missing)
            )
        raise SiteNotConfiguredError("ثبت سفارش داروپخش هنوز پیاده‌سازی نشده است.")
