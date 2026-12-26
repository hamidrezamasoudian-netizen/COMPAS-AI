"""آداپتورهای سایت‌های پخش. هر سایت جدید با ساخت یک فایل در همین پوشه اضافه می‌شود."""

from .base import SiteAdapter, SiteError, SiteNotConfiguredError
from .darupakhsh import DaruPakhshAdapter
from .razi import RaziAdapter

ADAPTERS = {
    "razi": RaziAdapter,
    "darupakhsh": DaruPakhshAdapter,
}


def get_adapter(site: str) -> SiteAdapter:
    key = (site or "").strip().lower()
    if key not in ADAPTERS:
        raise SiteError(f"سایت پشتیبانی‌نشده: {site}")
    return ADAPTERS[key]()


__all__ = [
    "SiteAdapter", "SiteError", "SiteNotConfiguredError",
    "RaziAdapter", "DaruPakhshAdapter", "get_adapter",
]
