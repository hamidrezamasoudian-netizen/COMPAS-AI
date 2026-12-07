# -*- coding: utf-8 -*-
"""
COMPAS-AI - ماژول اتوماسیون گوگل درایو و جیمیل (Selenium + Chrome Profile)
توسعه داده شده برای دکتر حمیدرضا مسعودیان
سازگار با تمامی نسخه‌های Selenium و سیستم‌عامل‌های ویندوز ۷/۸/۱۰/۱۱
"""

import os
import time
import sys

# ۱. تنظیم هوشمند کدپیج و UTF-8 برای محیط CMD ویندوز
if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stdin, 'reconfigure'):
            sys.stdin.reconfigure(encoding='utf-8', errors='replace')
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
    
    # ۲. راه‌اندازی ایمن و چند لایه برای جلوگیری از خطای executable_path یا نسخه Selenium
    if os.path.exists(chromedriver_path):
        # روش اول: Selenium 4+ با Service
        try:
            from selenium.webdriver.chrome.service import Service
            service = Service(executable_path=chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
        except Exception:
            driver = None
            
        # روش دوم: Selenium 3 با executable_path
        if driver is None:
            try:
                driver = webdriver.Chrome(executable_path=chromedriver_path, options=options)
            except Exception:
                driver = None
                
    # روش سوم: استفاده از درایور پیش‌فرض سیستم (در صورت نبود فایل یا عدم تطابق نسخه)
    if driver is None:
        try:
            driver = webdriver.Chrome(options=options)
        except Exception as e:
            print(f"[ERROR] خطا در اجرای مرورگر کروم: {e}")
            sys.exit(1)
        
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
        try:
            input()
        except Exception:
            pass
    return driver

def open_gmail(wait_login=True):
    print("[COMPAS-AI] Opening Gmail / در حال باز کردن جیمیل...")
    driver = get_chrome_driver()
    driver.get("https://mail.google.com")
    if wait_login:
        print("[COMPAS-AI] Please log in in browser if needed. Press Enter to continue...")
        print("[COMPAS-AI] در صورت نیاز در مرورگر لاگین کنید. برای ادامه کلید Enter را بزنید...")
        try:
            input()
        except Exception:
            pass
    return driver

def main():
    print("========================================")
    print("=== COMPAS-AI Google Automation App ===")
    print("========================================")
    print("1. Open Google Drive / باز کردن گوگل درایو")
    print("2. Open Gmail / باز کردن جیمیل")
    print("----------------------------------------")
    
    choice = ""
    try:
        choice = input("Select option (1 or 2): ").strip()
    except Exception:
        choice = "1"
        
    if choice == "2":
        open_gmail()
    else:
        open_google_drive()

if __name__ == "__main__":
    main()
