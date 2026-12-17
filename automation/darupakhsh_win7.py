from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service

DARUPAKHSH_URL = "https://smartorder.ondpline.com/user/login"


def create_driver():
    script_dir = Path(__file__).parent.resolve()
    driver_path = script_dir / "chromedriver.exe"
    if driver_path.exists():
        return webdriver.Chrome(service=Service(executable_path=str(driver_path)))
    # اگر chromedriver.exe در پوشه نبود، Selenium Manager خودش آن را پیدا می‌کند
    return webdriver.Chrome()


def login_darupakhsh():
    print("Starting SUPER-PATIENT version for slow internet...")
    driver = None
    try:
        driver = create_driver()

        # Increase timeout to 300 seconds (5 minutes)
        driver.set_page_load_timeout(300)

        print("Connecting to DaruPakhsh... Please wait.")
        try:
            driver.get(DARUPAKHSH_URL)
        except Exception:
            print("Notice: Page is taking too long to load, but the browser is still open.")
            print("You can try to REFRESH the page manually in Chrome.")

        print("\n" + "=" * 45)
        print("INSTRUCTIONS:")
        print("1. Wait for the login page to appear in Chrome.")
        print("2. If it fails, click 'Refresh' in Chrome.")
        print("3. Login manually and STAY in the dashboard.")
        print("4. When done, come here and press ENTER to close.")
        print("=" * 45)

        input("Press Enter ONLY when you want to close everything...")

    except Exception as e:
        print(f"Global Error: {e}")
        input("Press Enter to exit...")
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


if __name__ == "__main__":
    login_darupakhsh()
