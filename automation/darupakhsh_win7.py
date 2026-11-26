import time
from selenium import webdriver
from selenium.webdriver.common.by import By

# این نسخه با مرورگر Chrome یا Edge قدیمی ویندوز 7 سازگارتر است
def login_darupakhsh():
    print("در حال اجرای نسخه سازگار با ویندوز 7...")
    try:
        # استفاده از کروم (باید کروم نصب باشد)
        driver = webdriver.Chrome() 
        driver.get("https://smartorder.ondpline.com/user/login")
        
        print("سایت باز شد. لطفا نام کاربری و رمز را وارد کنید.")
        print("من منتظر می‌مانم تا شما وارد شوید و کپچا را بزنید...")
        
        # منتظر می‌مانیم تا شما دستی وارد شوید (چون ویندوز 7 در اتوماسیون کامل کمی حساس است)
        time.sleep(60) 
        
    except Exception as e:
        print(f"خطا: {e}")
        print("احتمالا نیاز به نصب webdriver متناسب با نسخه مرورگرتان دارید.")

if __name__ == "__main__":
    login_darupakhsh()
