"""ابزارهای کوچک برای خواندن متغیرهای محیطی و فایل .env"""

import os
from pathlib import Path


def load_env_file(filename: str = ".env") -> None:
    """خواندن ساده فایل .env در کنار همین فایل، بدون نیاز به کتابخانه اضافه.

    مقدارهایی که از قبل در محیط سیستم هستند بازنویسی نمی‌شوند.
    """
    path = Path(__file__).parent / filename
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def require_env(name: str, hint: str = "") -> str:
    """مقدار متغیر محیطی را برمی‌گرداند. اگر خالی باشد، اجرا را با پیام واضح متوقف می‌کند."""
    value = os.getenv(name, "").strip()
    if not value:
        message = f"متغیر محیطی {name} تنظیم نشده است."
        if hint:
            message += f" {hint}"
        raise SystemExit(message)
    return value
