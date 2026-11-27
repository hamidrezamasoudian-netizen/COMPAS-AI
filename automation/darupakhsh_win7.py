import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

def login_darupakhsh():
    print("Starting Windows 7 compatible version...")
    try:
        service_obj = Service("chromedriver.exe")
        driver = webdriver.Chrome(service=service_obj)
        
        print("Opening DaruPakhsh site...")
        driver.get("https://smartorder.ondpline.com/user/login")
        
        print("\n" + "="*40)
        print("ACTION REQUIRED:")
        print("1. Please login manually in the Chrome window.")
        print("2. After you are logged in, DO NOT close Chrome.")
        print("3. Come back to this Black Window (CMD) and press ENTER to finish.")
        print("="*40)
        
        input("Press Enter here ONLY when you want to close the browser...")
        
    except Exception as e:
        print(f"Error: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    login_darupakhsh()
