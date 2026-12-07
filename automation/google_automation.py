# -*- coding: utf-8 -*-
"""
COMPAS-AI - ماژول اتوماسیون گوگل درایو و جیمیل (Selenium + Chrome Profile)
توسعه داده شده برای دکتر حمیدرضا مسعودیان
سازگار با ساختار اصلی compas_ai_win7_agent.py
"""

import os
import time
import sys
from pathlib import Path

# تنظیم کدپیج و UTF-8 برای محیط CMD ویندوز
if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# استفاده از مسیر پروفایل دقیقاً مشابه compas_ai_win7_agent.py
CHROME_PROFILE_DIR = Path("C:/compas_chrome_profile")
CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)

def get_chrome_driver():
    script_dir = Path(__file__).parent.resolve()
    chromedriver_path = script_dir / "chromedriver.exe"
    
    options = Options()
    profile_abs_path = str(CHROME_PROFILE_DIR.resolve())
    options.add_argument(f"--user-data-dir={profile_abs_path}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--log-level=3")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("detach", True)
    options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    driver = None
    
    # روش اول: استفاده از Service و مسیر فایل chromedriver.exe موجود در پوشه
    if chromedriver_path.exists():
        try:
            from selenium.webdriver.chrome.service import Service
            service = Service(executable_path=str(chromedriver_path))
            driver = webdriver.Chrome(service=service, options=options)
        except Exception:
            driver = None

    # روش دوم: فراخوانی مستقیم درایور
    if driver is None and chromedriver_path.exists():
        try:
            driver = webdriver.Chrome(executable_path=str(chromedriver_path), options=options)
        except Exception:
            driver = None

    # روش سوم: استفاده از درایور پیش‌فرض کروم
    if driver is None:
        try:
            driver = webdriver.Chrome(options=options)
        except Exception as e:
            print(f"[ERROR] Chrome Driver initialization failed: {e}")
            sys.exit(1)
            
    try:
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    except Exception:
        pass
        
    driver.maximize_window()
    return driver

def open_google_drive():
    print("[COMPAS-AI] Opening Google Drive...")
    driver = get_chrome_driver()
    driver.get("https://drive.google.com")
    print("[COMPAS-AI] Google Drive opened in Chrome.")

def open_gmail():
    print("[COMPAS-AI] Opening Gmail...")
    driver = get_chrome_driver()
    driver.get("https://mail.google.com")
    print("[COMPAS-AI] Gmail opened in Chrome.")

def main():
    print("==============================================")
    print("=== COMPAS-AI Google Service Automation ===")
    print("==============================================")
    print("1. Open Google Drive")
    print("2. Open Gmail")
    print("----------------------------------------------")
    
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
