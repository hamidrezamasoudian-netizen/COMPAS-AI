"""
COMPAS-AI - ماژول اتوماسیون گوگل درایو و جیمیل (Selenium + Chrome Profile)
توسعه داده شده برای دکتر حمیدرضا مسعودیان
سازگار با تمام نسخه‌های Selenium (نسخه 3 و نسخه 4+) و ویندوز 7
"""

import os
import time
import sys

# تنظیم کدپیج محیط ویندوز برای نمایش درست متن‌های فارسی در CMD
if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def get_chrome_driver(profile_dir="chrome_profile"):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    user_data_path = os.path.join(script_dir, profile_dir)
    
    options = Options()
    options.add_argument(f"--user-data-dir={user_data_path}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    
    chromedriver_path = os.path.join(script_dir, "chromedriver.exe")
    
    driver = None
    if os.path.exists(chromedriver_path):
        # بررسی سازگاری با Selenium 4 و Selenium 3
        try:
            from selenium.webdriver.chrome.service import Service
            service = Service(executable_path=chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
        except Exception:
            try:
                driver = webdriver.Chrome(executable_path=chromedriver_path, options=options)
            except Exception:
                driver = webdriver.Chrome(options=options)
    else:
        driver = webdriver.Chrome(options=options)
        
    try:
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    except Exception:
        pass
        
    return driver

def open_google_drive(wait_login=True):
    print("[COMPAS-AI] Opening Google Drive / در حال باز کردن گوگل درایو...")
    driver = get_chrome_driver()
    driver.get("https://drive.google.com")
    if wait_login:
        print("[COMPAS-AI] Please log in in browser if needed. Press Enter to continue...")
        print("[COMPAS-AI] در صورت نیاز در مرورگر لاگین کنید. برای ادامه کلید Enter را بزنید...")
        try: input()
        except KeyboardInterrupt: pass
    return driver

def open_gmail(wait_login=True):
    print("[COMPAS-AI] Opening Gmail / در حال باز کردن جیمیل...")
    driver = get_chrome_driver()
    driver.get("https://mail.google.com")
    if wait_login:
        print("[COMPAS-AI] Please log in in browser if needed. Press Enter to continue...")
        print("[COMPAS-AI] در صورت نیاز در مرورگر لاگین کنید. برای ادامه کلید Enter را بزنید...")
        try: input()
        except KeyboardInterrupt: pass
    return driver

if __name__ == "__main__":
    print("=== COMPAS-AI Google Automation ===")
    print("1. Open Google Drive / باز کردن گوگل درایو")
    print("2. Open Gmail / باز کردن جیمیل")
    try:
        choice = input("Select (1 or 2): ").strip()
    except Exception:
        choice = "1"
        
    if choice == "1": open_google_drive()
    elif choice == "2": open_gmail()
