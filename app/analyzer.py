"""تحلیل ساده پیام ویزیتور و تبدیل آن به فهرست اقلام سفارش.

این تحلیل قاعده‌محور است و به سرویس بیرونی نیاز ندارد. بعداً می‌توان
تحلیل با مدل زبانی را به عنوان لایه دوم اضافه کرد.
"""

import re

DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

UNITS = (
    "عدد", "تا", "بسته", "جعبه", "شیشه", "ویال", "ورق", "تیوب",
    "قوطی", "آمپول", "استریپ", "بلیستر", "ساشه", "کارتن",
)
_UNIT_PATTERN = "|".join(UNITS)

STOP_WORDS = {
    "سلام", "علیک", "علیکم", "درود", "ممنون", "مرسی", "سپاس",
    "لطفا", "لطفاً", "ببخشید", "خسته", "نباشید", "وقت", "بخیر",
    "صبح", "شب", "ظهر", "چطوری", "خوبی", "باشه", "بله", "نه",
    "اوکی", "ok", "hi", "hello", "thanks",
}

_QTY_FIRST = re.compile(
    rf"^(\d+(?:[./]\d+)?)\s*(?:{_UNIT_PATTERN})?\s+(.+)$"
)
_QTY_LAST = re.compile(
    rf"^(.+?)\s+(?:[:x×*]\s*)?(?:{_UNIT_PATTERN}\s*)?(\d+(?:[./]\d+)?)\s*(?:{_UNIT_PATTERN})?$"
)
_ONLY_QTY = re.compile(rf"^(\d+(?:[./]\d+)?)\s*({_UNIT_PATTERN})$")
_UNIT_TAIL = re.compile(rf"^(.+?)\s+({_UNIT_PATTERN})$")


def normalize_text(text: str) -> str:
    text = (text or "").translate(DIGIT_MAP)
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize_name(name: str) -> str:
    name = normalize_text(name).lower()
    name = re.sub(r"[^\w\s\u0600-\u06FF]", "", name)
    return re.sub(r"\s+", " ", name).strip()


def _split_parts(text: str) -> list:
    parts = []
    for line in (text or "").splitlines():
        for piece in re.split(r"[،,;؛]", line):
            piece = piece.strip()
            if piece:
                parts.append(piece)
    return parts


def _parse_part(part: str) -> dict:
    cleaned = normalize_text(part).strip(" .:-")
    name, qty, unit = cleaned, 1.0, ""

    m = _QTY_FIRST.match(cleaned)
    if m and not _is_product_unit_word(m.group(2)):
        qty = float(m.group(1))
        name = m.group(2).strip()
    else:
        m = _QTY_LAST.match(cleaned)
        if m:
            name = m.group(1).strip()
            qty = float(m.group(2))
        else:
            m = _ONLY_QTY.match(cleaned)
            if m:
                qty = float(m.group(1))
                name = ""
                unit = m.group(2)

    u = _UNIT_TAIL.match(name)
    if u and not unit:
        name, unit = u.group(1).strip(), u.group(2)

    if qty <= 0 or qty > 100000:
        qty = 1.0
    return {"raw": part.strip(), "name": name.strip(), "qty": qty, "unit": unit}


def _is_product_unit_word(name: str) -> bool:
    """جلوگیری از اشتباه در جمله‌هایی مثل «۲ تا شربت» که در آن‌ها «تا» واحد است."""
    first = name.split()[0] if name.split() else ""
    return first in STOP_WORDS


def is_noise(part: str) -> bool:
    cleaned = normalize_name(part)
    if not cleaned:
        return True
    words = cleaned.split()
    return all(word in STOP_WORDS for word in words)


def parse_message(text: str) -> list:
    """فهرست اقلام را از متن پیام بیرون می‌کشد: [{"name", "qty", "unit", "raw"}, ...]"""
    items = []
    for part in _split_parts(text):
        if is_noise(part):
            continue
        item = _parse_part(part)
        if not item["name"] or item["name"] in UNITS:
            continue
        items.append(item)
    return items
