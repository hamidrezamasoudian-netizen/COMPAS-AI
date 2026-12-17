import sys

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; COMPAS-AI/1.0)"}


def check_stock(url, medicine_name, timeout=10):
    """
    یک تابع نمونه برای بررسی موجودی دارو در یک سایت فروشگاهی.
    ساختار صفحه در هر سایت فرق می‌کند. در صورت نیاز، بخش جستجو را تغییر دهید.
    """
    print(f"Checking stock: {medicine_name} ...")
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        if medicine_name.lower() in response.text.lower():
            print("Result: medicine found on the page.")
            return True
        print("Result: medicine not found or out of stock.")
        return False
    except requests.RequestException as e:
        print(f"Connection error: {e}")
        return None


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python check_medicine.py <search_url> <medicine_name>")
        sys.exit(1)
    check_stock(sys.argv[1], sys.argv[2])
