
import os
import time
import shutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, UnexpectedAlertPresentException
import platform

class LottoDownloader:
    def __init__(self, download_dir="./"):
        self.download_dir = os.path.abspath(download_dir)
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)
        
        # Setup Chrome options
        self.options = Options()
        # self.options.add_argument("--headless")  # Run in headless mode if needed, but UI interaction might fail if detected
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--disable-dev-shm-usage")
        
        # Set download preference
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        self.options.add_experimental_option("prefs", prefs)
        
        self.driver = None

    def start_driver(self):
        print("Starting Browser...")
        #aarch64 여부확인
        is_arm = platform.machine() in ("aarch64","arm64")
        if is_arm:
            # system chromium, chromedriver사용
            self.options.binary_location = "/usr/bin/chromium-browser"
            service = Service(executable_path="/usr/bin/chromedriver")
        else:
            from webdriver_manager.chrome import ChromeDriverManager
            service = Service(ChromeDriverManager().install())

        self.driver = webdriver.Chrome(service=service, options=self.options)
        self.driver.implicitly_wait(10)

    def close_driver(self):
        if self.driver:
            self.driver.quit()

    def download_excel(self):
        url = "https://dhlottery.co.kr/lt645/result"
        output_file = os.path.join(self.download_dir, "lotto_history.xls")
        
        # Remove existing file if present
        if os.path.exists(output_file):
            os.remove(output_file)

        try:
            print(f"Navigating to {url}...")
            self.driver.get(url)

            # 1. Select Start Draw = 1
            print("Selecting Start Draw: 1")
            start_select = Select(self.driver.find_element(By.ID, "srchStrLtEpsd"))
            start_select.select_by_value("1")

            # Wait for end draw select to update after start draw change
            time.sleep(1)

            # 2. Select End Draw = Latest
            print("Selecting End Draw: Latest")
            end_select = Select(self.driver.find_element(By.ID, "srchEndLtEpsd"))
            # Select the last option (latest draw number)
            last_index = len(end_select.options) - 1
            end_select.select_by_value(str(last_index))
            latest_draw = end_select.first_selected_option.text
            print(f"Latest draw identified as: {latest_draw}")

            # 3. Click Query Button
            print("Clicking Query Button...")
            query_btn = self.driver.find_element(By.ID, "btnWnNoPop")
            query_btn.click()

            # Handle potential alert if range is invalid (shouldn't be)
            try:
                WebDriverWait(self.driver, 3).until(EC.alert_is_present())
                alert = self.driver.switch_to.alert
                print(f"Alert detected: {alert.text}")
                alert.accept()
            except TimeoutException:
                pass

            # 4. Wait for Excel Download Button and Click
            print("Waiting for Excel Download Button...")
            # It's in a modal, might need to wait for visibility
            download_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.ID, "btnExcelDown"))
            )
            download_btn.click()
            print("Download started...")

            # 5. Wait for file to appear
            max_wait = 30
            waited = 0
            # The file usually downloads as 'excel.xls' or similar generic name often, possibly 'lotto_result.xls'
            # We need to find the newest file in the dir
            downloaded_file = None
            while waited < max_wait:
                files = [f for f in os.listdir(self.download_dir) if f.endswith(".xls") or f.endswith(".xlsx")]
                if files:
                    # Find the most recently created file
                    newest_file = max([os.path.join(self.download_dir, f) for f in files], key=os.path.getctime)
                    # Check if it's finished downloading (not .crdownload)
                    if not newest_file.endswith(".crdownload"):
                        downloaded_file = newest_file
                        break
                time.sleep(1)
                waited += 1
            
            if downloaded_file:
                print(f"Downloaded: {downloaded_file}")
                # Rename to standard name
                shutil.move(downloaded_file, output_file)
                print(f"Saved to: {output_file}")
                return output_file
            else:
                print("Download timed out.")
                return None

        except Exception as e:
            print(f"Error occurred: {e}")
            return None

if __name__ == "__main__":
    downloader = LottoDownloader()
    try:
        downloader.start_driver()
        downloader.download_excel()
    finally:
        downloader.close_driver()
