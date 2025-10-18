"""
Google Maps Scraper - Main scraping logic
Handles navigation, scrolling, and data extraction
"""
import time
import os
import pandas as pd
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from config import Config
from browser_driver import BrowserDriver
from parser import GoogleMapsParser


class GoogleMapsScraper:
    """Main scraper class that orchestrates the scraping process."""
    
    def __init__(self):
        """Initialize the scraper with configuration and dependencies."""
        self.config = Config()
        self.config.validate_config()
        
        self.browser_driver = BrowserDriver(self.config)
        self.parser = GoogleMapsParser()
        
        self.driver = None
        self.wait = None
        self.scraped_data = []
        self.seen_listings = set()
        self.csv_file_path = None
        self.csv_headers_written = False
    
    def setup(self):
        """Setup the browser driver."""
        self.driver, self.wait = self.browser_driver.setup_driver()
        return self
    
    def scrape(self, search_query):
        """Main scraping method."""
        try:
            print(f"\n🔍 Starting scrape for: {search_query}")
            
            # Setup CSV file for incremental saving
            self._setup_csv_file()
            
            # Navigate to Google Maps
            self._navigate_to_maps()
            
            # Handle popups
            self._handle_initial_popups()
            
            # Perform search
            self._search_google_maps(search_query)
            
            # Scroll to load more listings
            self._scroll_listings()
            
            # Collect and process listings
            listings = self._collect_listing_elements()
            self._extract_data_from_listings(listings)
            
            # Return final results
            return self._get_final_results()
            
        except Exception as e:
            print(f"❌ Scraping failed: {e}")
            raise
        finally:
            self.cleanup()
    
    def _setup_csv_file(self):
        """Setup CSV file for incremental saving."""
        os.makedirs(self.config.OUTPUT_FOLDER, exist_ok=True)
        self.csv_file_path = self.config.get_output_path()
        
        # Add timestamp to filename to avoid overwriting
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(self.csv_file_path)
        self.csv_file_path = f"{name}_{timestamp}{ext}"
        
        print(f"📄 CSV file ready: {self.csv_file_path}")
    
    def _save_single_record(self, business_data):
        """Save a single business record to CSV immediately."""
        try:
            import csv
            
            # Define CSV headers
            headers = [
                "Name", "Address", "Phone", "Website", "Rating", "ReviewCount", 
                "BusinessType", "Hours", "Facebook", "Instagram", "X/Twitter", "LinkedIn"
            ]
            
            # Write headers if first time
            if not self.csv_headers_written:
                with open(self.csv_file_path, 'w', newline='', encoding='utf-8-sig') as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)
                self.csv_headers_written = True
                print(f"📝 CSV headers written to {self.csv_file_path}")
            
            # Append the record
            with open(self.csv_file_path, 'a', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file)
                row = [
                    business_data["Name"],
                    business_data["Address"],
                    business_data["Phone"],
                    business_data["Website"],
                    business_data["Rating"],
                    business_data["ReviewCount"],
                    business_data["BusinessType"],
                    business_data["Hours"],
                    business_data["Facebook"],
                    business_data["Instagram"],
                    business_data["X/Twitter"],
                    business_data["LinkedIn"]
                ]
                writer.writerow(row)
            
            print(f"💾 Saved to CSV: {business_data['Name']}")
            
        except Exception as e:
            print(f"❌ Error saving to CSV: {e}")
    
    def _get_final_results(self):
        """Get final results summary."""
        df = pd.DataFrame(self.scraped_data)
        
        print(f"\n✅ Scraping completed!")
        print(f"📊 Summary:")
        print(f"   Total businesses found: {len(self.scraped_data)}")
        print(f"   CSV file: {self.csv_file_path}")
        print(f"   Data saved incrementally - no data lost!")
        
        return df
    
    def _navigate_to_maps(self):
        """Navigate to Google Maps."""
        print("📍 Opening Google Maps...")
        self.driver.get("https://www.google.com/maps")
        time.sleep(3)
    
    def _handle_initial_popups(self):
        """Handle Google Maps cookie/TOS popups."""
        try:
            # Create a shorter wait for popups (5 seconds)
            short_wait = WebDriverWait(self.driver, 5)
            accept_button = short_wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(., 'I agree') or contains(., 'Accept all')]")
                )
            )
            accept_button.click()
            time.sleep(1)
            print("✅ Accepted cookies")
        except TimeoutException:
            print("⏭️  No popup found (already accepted or not present)")
    
    def _search_google_maps(self, search_query):
        """Perform search on Google Maps."""
        print(f"🔍 Searching for: {search_query}")
        
        search_box = self.wait.until(EC.presence_of_element_located((By.ID, "searchboxinput")))
        search_box.clear()
        search_box.send_keys(search_query)
        
        search_button = self.wait.until(EC.element_to_be_clickable((By.ID, "searchbox-searchbutton")))
        search_button.click()
        
        time.sleep(5)
        print("✅ Search completed")
    
    def _scroll_listings(self):
        """Scroll through listings to load more results."""
        print(f"\n📜 Scrolling to load more listings ({self.config.SCROLL_ITERATIONS} iterations)...")
        
        for i in range(self.config.SCROLL_ITERATIONS):
            try:
                self.driver.execute_script("document.querySelector('div[role=\"feed\"]').scrollBy(0, 1200);")
            except Exception:
                self.driver.execute_script("window.scrollBy(0, 1200);")
            
            time.sleep(self.config.SCROLL_PAUSE_TIME)
            if (i + 1) % 5 == 0:
                print(f"  ├─ Scrolled {i + 1}/{self.config.SCROLL_ITERATIONS}")
        
        print("✅ Scrolling completed")
    
    def _collect_listing_elements(self):
        """Collect all listing elements from the page."""
        try:
            # Try multiple selectors for listings based on real structure
            selectors = [
                ".Nv2PK.THOPZb.CpccDe",  # From your example
                ".Nv2PK",  # Fallback
                "div[role='article']",  # Alternative
                ".hfpxzc",  # Link elements
            ]
            
            results = []
            for selector in selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    results = elements
                    break
            
            print(f"\n📋 Found {len(results)} listings")
            return results
        except Exception as e:
            print(f"❌ Error collecting listings: {e}")
            return []
    
    def _extract_data_from_listings(self, listings):
        """Extract data from all listings."""
        print(f"\n⚙️  Extracting details from {len(listings)} listings...\n")
        
        for idx, listing in enumerate(listings):
            try:
                details = self._click_and_extract_listing(listing)
                
                if details is None:
                    print(f"[{idx + 1}] ⏭️  Skipped - could not extract data")
                    continue
                
                # Check if we got meaningful data
                if details["name"] == "N/A" or len(details["name"]) < 2:
                    print(f"[{idx + 1}] ⏭️  Skipped - no valid business name found")
                    continue
                
                # Skip duplicates
                key = (details["name"], details["phone"])
                if key in self.seen_listings:
                    print(f"[{idx + 1}] ⏭️  Duplicate: {details['name']}")
                    continue
                
                self.seen_listings.add(key)
                
                # Add to results
                business_record = {
                    "Name": details["name"],
                    "Address": details["address"],
                    "Phone": details["phone"],
                    "Website": details["website"],
                    "Rating": details["rating"],
                    "ReviewCount": details["reviews"],
                    "BusinessType": details["business_type"],
                    "Hours": details["hours"],
                    "Facebook": details["facebook"],
                    "Instagram": details["instagram"],
                    "X/Twitter": details["x_twitter"],
                    "LinkedIn": details["linkedin"]
                }
                
                self.scraped_data.append(business_record)
                
                # Save immediately to CSV (incremental saving)
                self._save_single_record(business_record)
                
                print(f"[{idx + 1}] ✅ {details['name']} | {details['phone']} | 💾 SAVED")
                time.sleep(1)  # Slightly longer delay to avoid issues
                
            except Exception as e:
                print(f"[{idx + 1}] ❌ Error processing listing: {e}")
                time.sleep(0.5)  # Short delay even on errors
                continue
    
    def _click_and_extract_listing(self, listing_element):
        """Click a listing and extract its details."""
        try:
            # Scroll into view
            self.driver.execute_script("arguments[0].scrollIntoView(true);", listing_element)
            time.sleep(0.5)
            
            # Click the listing
            try:
                listing_element.click()
            except Exception:
                self.driver.execute_script("arguments[0].click();", listing_element)
            
            # Wait longer for details panel to load completely
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='main']")))
            time.sleep(self.config.CLICK_PAUSE_TIME + 1)  # Extra wait time
            
            # Wait for business name to be loaded (critical element)
            try:
                self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1.DUwDvf, .qBF1Pd")))
            except Exception:
                pass  # Continue even if this specific element isn't found
            
            # Get page source after everything is loaded
            page_source = self.driver.page_source
            details = self.parser.parse_listing_details(page_source)
            
            # Debug: Print what we extracted
            print(f"    DEBUG - Extracted: {details['name']} | {details['phone']} | {details['address'][:50] if len(details['address']) > 50 else details['address']}")
            
            return details
        except Exception as e:
            print(f"  ❌ Error extracting listing: {e}")
            return None
    
    def cleanup(self):
        """Clean up resources."""
        if self.browser_driver:
            self.browser_driver.quit()
    
    def get_scraped_data(self):
        """Get the scraped data as a DataFrame."""
        return pd.DataFrame(self.scraped_data)