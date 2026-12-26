"""قرارداد مشترک آداپتور سایت‌های پخش."""


class SiteError(Exception):
    """خطای عمومی آداپتور سایت."""


class SiteNotConfiguredError(SiteError):
    """آداپتور ساخته شده ولی انتخابگرها یا مراحل ثبت سفارش هنوز تنظیم نشده‌اند."""


class SiteAdapter:
    name = ""

    def place_order(self, order: dict) -> dict:
        """سفارش را در سایت ثبت می‌کند.

        order: دیکشنری سفارش با کلید items (هر قلم: name, qty, unit)
        خروجی: {"status": "placed" | "partial", "message": "...", "ref": "..."}
        """
        raise NotImplementedError
