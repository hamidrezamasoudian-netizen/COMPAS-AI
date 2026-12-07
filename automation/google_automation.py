"""
COMPAS-AI - ماژول اتوماسیون گوگل درایو و جیمیل (Selenium + Chrome Profile)
توسعه داده شده برای دکتر حمیدرضا مسعودیان
قابلیت:
- باز کردن گوگل درایو و جیمیل با حفظ نشست (Session) و پروفایل کروم
- جلوگیری از تشخیص ربات توسط گوگل (--disable-blink-features=AutomationControlled)
- ورودی اول دستی برای گذر از ورود/CAPTCHA و خروجی پایدار برای اجراهای بعدی
"""

import os
import time
import sys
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
    if os.path.exists(chromedriver_path):
        driver = webdriver.Chrome(executable_path=chromedriver_path, options=options)
    else:
        driver = webdriver.Chrome(options=options)
        
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def open_google_drive(wait_login=True):
    print("[COMPAS-AI] در حال باز کردن گوگل درایو...")
    driver = get_chrome_driver()
    driver.get("https://drive.google.com")
    if wait_login:
        print("[COMPAS-AI] اگر بار اول است، لطفا ورود و لاگین/کپچا را در مرورگر انجام دهید.")
        print("[COMPAS-AI] برای ادامه یا ذخیره جلسه، کلید Enter را در ترمینال بزنید...")
        try: input()
        except KeyboardInterrupt: pass
    return driver

def open_gmail(wait_login=True):
    print("[COMPAS-AI] در حال باز کردن جیمیل...")
    driver = get_chrome_driver()
    driver.get("https://mail.google.com")
    if wait_login:
        print("[COMPAS-AI] اگر بار اول است، لطفا ورود و لاگین/کپچا را در مرورگر انجام دهید.")
        print("[COMPAS-AI] برای ادامه یا ذخیره جلسه، کلید Enter را در ترمینال بزنید...")
        try: input()
        except KeyboardInterrupt: pass
    return driver

if __name__ == "__main__":
    print("=== اتوماسیون خدمات گوگل COMPAS-AI ===")
    print("1. باز کردن گوگل درایو")
    print("2. باز کردن جیمیل")
    choice = input("انتخاب شما (1 یا 2): ").strip()
    if choice == "1": open_google_drive()
    elif choice == "2": open_gmail()
