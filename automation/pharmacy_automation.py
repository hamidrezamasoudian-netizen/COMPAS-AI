import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

def open_pharmacy_site(url, site_name):
    print(f"Starting SUPER-PATIENT version for {site_name}...")
    driver = None
    try:
        # Use the chromedriver.exe in the same folder
        service_obj = Service("chromedriver.exe")
        driver = webdriver.Chrome(service=service_obj)
        
        # High timeout for slow internet
        driver.set_page_load_timeout(300) 
        
        print(f"Connecting to {site_name}... Please wait.")
        try:
            driver.get(url)
        except Exception as e:
            print("Notice: Page is taking too long to load, but the browser is still open.")
            print("You can try to REFRESH the page manually in Chrome.")

        print("\n" + "="*45)
        print("INSTRUCTIONS:")
        print(f"1. Wait for the {site_name} login page to appear.")
        print("2. If it fails, click 'Refresh' in Chrome.")
        print("3. Login manually and STAY in the dashboard.")
        print("4. When done, come here and press ENTER to close.")
        print("="*45)
        
        input("Press Enter ONLY when you want to close everything...")
        
    except Exception as e:
        print(f"Global Error: {e}")
        input("Press Enter to exit...")
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

if __name__ == "__main__":
    # You can change the URL here for different sites
    RAZI_URL = "https://my.razico.ir/"
    open_pharmacy_site(RAZI_URL, "Razi Co")
