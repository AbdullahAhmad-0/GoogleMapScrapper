"""
Google Maps Scraper - Main scraping logic
Handles navigation via direct search URL, scrolling, and data extraction
"""
import time
import os
import sys
import re
import datetime
import csv
import urllib.parse
import pandas as pd
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from config import Config
from browser_driver import BrowserDriver
from parser import GoogleMapsParser


def log_progress(msg: str):
    """Write live progress directly to stderr so Node.js backend streams it in real-time."""
    sys.stderr.write(f"{msg}\n")
    sys.stderr.flush()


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
        self.seen_phones = set()
        self.csv_file_path = None
        self.csv_headers_written = False
    
    def setup(self):
        """Setup the browser driver."""
        self.driver, self.wait = self.browser_driver.setup_driver()
        return self
    
    def scrape(self, search_query: str, max_results: int = None, max_scrolls: int = None):
        """Main scraping method using direct search URL navigation."""
        try:
            log_progress(f"🔍 Starting Google Maps scrape for query: '{search_query}'")
            
            # Setup CSV file for incremental saving
            self._setup_csv_file()
            
            # 1. Directly navigate to URL-encoded Google Maps search
            # This completely bypasses the search box input and search button timeouts
            encoded_query = urllib.parse.quote_plus(search_query.strip())
            direct_url = f"https://www.google.com/maps/search/{encoded_query}?hl=en"
            
            log_progress(f"📍 Navigating directly to Maps search URL: {direct_url}")
            try:
                self.driver.get(direct_url)
            except TimeoutException:
                log_progress("⚠️ Direct URL navigation reached timeout, continuing with loaded DOM...")
            
            time.sleep(1.5)
            
            # Quick check for initial cookie / consent dialogs
            self._handle_initial_popups()
            
            # 2. Wait for search results container to appear
            log_progress("⏳ Waiting for Google Maps results feed to render...")
            has_results = self._wait_for_search_results()
            if not has_results:
                log_progress(f"ℹ️ No businesses found on Google Maps for: '{search_query}'")
                return self._get_final_results()
            
            # 3. Scroll to load more listings in the feed
            self._scroll_listings(max_scrolls)
            
            # 4. Collect listing cards
            listings = self._collect_listing_elements()
            if not listings:
                # Check if search directly landed on a single business detail view
                single_detail = self._try_extract_single_landing()
                if single_detail:
                    self._save_record(single_detail)
                return self._get_final_results()
                
            log_progress(f"📋 Found {len(listings)} listings in feed. Extracting details...")
            self._extract_data_from_listings(listings, max_results)
            
            log_progress(f"✅ Scraping completed! {len(self.scraped_data)} businesses successfully extracted.")
            return self._get_final_results()
            
        except Exception as e:
            log_progress(f"❌ Scraping failed: {e}")
            raise
        finally:
            self.cleanup()
    
    def _setup_csv_file(self):
        """Setup CSV file for incremental saving."""
        os.makedirs(self.config.OUTPUT_FOLDER, exist_ok=True)
        self.csv_file_path = self.config.get_output_path()
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(self.csv_file_path)
        self.csv_file_path = f"{name}_{timestamp}{ext}"
        
        log_progress(f"📄 CSV output ready: {self.csv_file_path}")
    
    def _save_record(self, details: dict) -> bool:
        """Add record to dataset and save to CSV with strict validity and uniqueness checks."""
        name = details.get("name", "N/A").strip()
        phone = details.get("phone", "N/A").strip()
        
        # Strictly reject placeholder or generic titles
        lower_name = name.lower()
        if (
            not name
            or name == "N/A"
            or len(name) < 2
            or lower_name in ["results", "search results", "all results", "sponsored", "filter", "filters"]
            or lower_name.startswith("results for")
            or lower_name.startswith("showing results")
        ):
            return False
            
        # Deduplicate by phone if phone is present and valid
        clean_phone = re.sub(r'\D', '', phone) if phone and phone != "N/A" else ""
        if clean_phone and len(clean_phone) >= 7:
            if clean_phone in self.seen_phones:
                return False
            self.seen_phones.add(clean_phone)
        
        # Deduplicate by (name, phone)
        key = (lower_name, clean_phone or phone)
        if key in self.seen_listings:
            return False
            
        self.seen_listings.add(key)
        
        business_record = {
            "Name": name,
            "Address": details.get("address", "N/A"),
            "Phone": phone,
            "Website": details.get("website", "N/A"),
            "Rating": details.get("rating", "N/A"),
            "ReviewCount": details.get("reviews", "N/A"),
            "BusinessType": details.get("business_type", "N/A"),
            "Hours": details.get("hours", "N/A"),
            "PlaceId": details.get("place_url", ""),
            "Facebook": details.get("facebook", "N/A"),
            "Instagram": details.get("instagram", "N/A"),
            "X/Twitter": details.get("x_twitter", "N/A"),
            "LinkedIn": details.get("linkedin", "N/A"),
        }
        
        self.scraped_data.append(business_record)
        self._save_single_record(business_record)
        return True

    def _save_single_record(self, business_data: dict):
        """Save a single business record to CSV immediately."""
        try:
            headers = [
                "Name", "Address", "Phone", "Website", "Rating", "ReviewCount", 
                "BusinessType", "Hours", "Facebook", "Instagram", "X/Twitter", "LinkedIn"
            ]
            
            if not self.csv_headers_written:
                with open(self.csv_file_path, 'w', newline='', encoding='utf-8-sig') as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)
                self.csv_headers_written = True
            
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
            
        except Exception as e:
            log_progress(f"⚠️ Error saving to CSV: {e}")
    
    def _get_final_results(self) -> pd.DataFrame:
        """Get final results summary DataFrame."""
        df = pd.DataFrame(self.scraped_data)
        log_progress(f"📊 Summary: {len(self.scraped_data)} businesses found. Saved to {self.csv_file_path}")
        return df
    
    def _handle_initial_popups(self):
        """Handle Google Maps cookie/TOS/consent popups across regions."""
        try:
            current_url = self.driver.current_url.lower()
            if "consent.google." in current_url:
                log_progress("🛡️ Handling Google consent redirection screen...")
                consent_buttons = [
                    "//button[contains(., 'Accept all') or contains(., 'I agree') or contains(., 'Agree')]",
                    "//form[contains(@action, 'consent')]//button",
                ]
                for xpath in consent_buttons:
                    try:
                        btn = WebDriverWait(self.driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, xpath))
                        )
                        btn.click()
                        time.sleep(1.5)
                        break
                    except Exception:
                        continue

            # Check for in-page dialog popups
            short_wait = WebDriverWait(self.driver, 2)
            popup_xpaths = [
                "//button[contains(., 'Accept all') or contains(., 'I agree') or contains(., 'Agree') or contains(., 'Accept')]",
                "//button[contains(@aria-label, 'Accept all') or contains(@aria-label, 'Agree')]",
                "//div[@role='dialog']//button[contains(., 'Accept') or contains(., 'Agree')]",
                "//button[contains(., 'Stay signed out')]",
            ]
            
            for xpath in popup_xpaths:
                try:
                    accept_button = short_wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                    accept_button.click()
                    time.sleep(0.5)
                    log_progress("✅ Dismissed initial dialog / cookies")
                    break
                except TimeoutException:
                    continue
        except Exception:
            pass

    def _wait_for_search_results(self) -> bool:
        """Wait for Google Maps results feed, cards, or single landing to appear."""
        result_feed_selectors = [
            (By.CSS_SELECTOR, "div[role='feed']"),
            (By.CSS_SELECTOR, "div.Nv2PK"),
            (By.CSS_SELECTOR, "a.hfpxzc"),
            (By.CSS_SELECTOR, "div[role='main'] h1.DUwDvf"),
            (By.XPATH, "//div[contains(@aria-label, 'Results for')]"),
            (By.XPATH, "//div[@role='feed']"),
        ]
        
        no_results_indicators = [
            "//div[contains(text(), \"Google Maps can't find\")]",
            "//div[contains(text(), 'No results found')]",
            "//span[contains(text(), 'No results')]",
            "//div[contains(text(), 'make sure all words are spelled correctly')]",
        ]
        
        start_time = time.time()
        timeout = min(self.config.WAIT_TIMEOUT, 20)
        
        while time.time() - start_time < timeout:
            for by, sel in result_feed_selectors:
                try:
                    elements = self.driver.find_elements(by, sel)
                    if elements and len(elements) > 0:
                        time.sleep(1)
                        return True
                except Exception:
                    pass
                    
            for xpath in no_results_indicators:
                try:
                    no_res = self.driver.find_elements(By.XPATH, xpath)
                    if no_res and len(no_res) > 0 and no_res[0].is_displayed():
                        return False
                except Exception:
                    pass
                    
            time.sleep(0.5)
            
        log_progress("⚠️ Feed container wait reached limit; continuing with available page elements...")
        return True

    def _try_extract_single_landing(self) -> dict:
        """Extract business details when Google Maps lands directly on a single business."""
        try:
            name_elem = self.driver.find_elements(By.CSS_SELECTOR, "h1.DUwDvf, .DUwDvf")
            if name_elem and name_elem[0].is_displayed():
                page_source = self.driver.page_source
                details = self.parser.parse_listing_details(page_source)
                if details and details["name"] != "N/A":
                    log_progress(f"🎯 Direct business landing: {details['name']}")
                    if "/maps/place/" in self.driver.current_url:
                        details["place_url"] = self.driver.current_url
                    return details
        except Exception:
            pass
        return None
    
    def _scroll_listings(self, max_scrolls: int = None):
        """Scroll through listings feed to trigger lazy-loaded businesses."""
        iterations = max_scrolls or self.config.SCROLL_ITERATIONS
        log_progress(f"📜 Scrolling results feed ({iterations} iterations)...")
        
        for i in range(iterations):
            try:
                self.driver.execute_script("""
                    const feed = document.querySelector('div[role="feed"]') || 
                                 document.querySelector('.m6QErb.DxyBCb.kA9KIf.dS8AEf') ||
                                 document.querySelector("div[aria-label*='Results']");
                    if (feed) {
                        feed.scrollBy(0, 1500);
                    } else {
                        window.scrollBy(0, 1500);
                    }
                """)
            except Exception:
                pass
            
            time.sleep(self.config.SCROLL_PAUSE_TIME)
            
            # Check if reached the end of list
            try:
                end_reached = self.driver.execute_script("""
                    const endText = document.querySelector('.HlvSq') || document.querySelector('.PbZDve');
                    return endText !== null;
                """)
                if end_reached:
                    log_progress(f"  ├─ Reached end of results at iteration {i + 1}/{iterations}")
                    break
            except Exception:
                pass
                
            if (i + 1) % 5 == 0:
                log_progress(f"  ├─ Scrolled {i + 1}/{iterations} iterations")
        
        log_progress("✅ Scrolling completed")
    
    def _collect_listing_elements(self):
        """Collect all business listing elements from the search results panel."""
        try:
            selectors = [
                "div.Nv2PK",
                ".Nv2PK.THOPZb.CpccDe",
                "div[role='feed'] > div > div > a.hfpxzc",
                "a.hfpxzc",
                "div[role='article']",
            ]
            
            results = []
            for selector in selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements and len(elements) > 0:
                    results = elements
                    break
            
            return results
        except Exception as e:
            log_progress(f"❌ Error collecting listings: {e}")
            return []
    
    def _extract_data_from_card(self, listing_element) -> dict:
        """Extract all available data directly visible on the search card without clicking."""
        data = {
            "name": "N/A",
            "phone": "N/A",
            "address": "N/A",
            "website": "N/A",
            "rating": "N/A",
            "reviews": "N/A",
            "business_type": "N/A",
            "hours": "N/A",
            "place_url": "",
            "facebook": "N/A",
            "instagram": "N/A",
            "x_twitter": "N/A",
            "linkedin": "N/A",
        }
        try:
            # 1. Place link and name from a.hfpxzc
            link_elem = listing_element.find_elements(By.CSS_SELECTOR, "a.hfpxzc")
            if link_elem:
                href = link_elem[0].get_attribute("href")
                if href:
                    data["place_url"] = href
                aria_label = link_elem[0].get_attribute("aria-label")
                if aria_label:
                    data["name"] = aria_label.strip()
                    
            # Fallback for name from .qBF1Pd
            if data["name"] == "N/A":
                title_elem = listing_element.find_elements(By.CSS_SELECTOR, ".qBF1Pd")
                if title_elem and title_elem[0].text.strip():
                    data["name"] = title_elem[0].text.strip()
                    
            # 2. Rating from .MW4etd or .ZkrAhe
            rating_elem = listing_element.find_elements(By.CSS_SELECTOR, "span.MW4etd, span.ZkrAhe")
            if rating_elem and rating_elem[0].text.strip():
                data["rating"] = rating_elem[0].text.strip()
                
            # 3. Reviews count from .UY7F9
            reviews_elem = listing_element.find_elements(By.CSS_SELECTOR, "span.UY7F9")
            if reviews_elem and reviews_elem[0].text.strip():
                data["reviews"] = reviews_elem[0].text.strip().replace("(", "").replace(")", "").strip()
                
            # 4. Website from card button/anchor
            web_anchors = listing_element.find_elements(By.CSS_SELECTOR, "a[data-value='Website'], a.lcr4fd")
            for a in web_anchors:
                w_href = a.get_attribute("href")
                if w_href and "google.com" not in w_href:
                    data["website"] = w_href
                    break

            # 5. Card text lines parsing for phone, address, business_type, hours
            card_text = listing_element.text
            if card_text:
                lines = [line.strip() for line in card_text.split("\n") if line.strip()]
                sub_lines = [l for l in lines if l.lower() != data["name"].lower()]
                
                # Check for phone directly in card lines
                for line in sub_lines:
                    phone_match = re.search(r'(\+?\d{1,4}[\s\-]?)?(\(?0?\d{2,4}\)?[\s\-]?)?[\d\s\-]{7,}\d', line)
                    if phone_match and data["phone"] == "N/A":
                        candidate = phone_match.group(0).strip()
                        if not re.search(r':\d{2}', candidate):
                            digits_count = len(re.sub(r'\D', '', candidate))
                            if 9 <= digits_count <= 15:
                                data["phone"] = candidate
                                break

                for line in sub_lines:
                    tokens = [t.strip() for t in re.split(r'[\u22c5\u00b7\u2022|•·]', line) if t.strip()]
                    for token in tokens:
                        # Skip time/hours
                        if re.search(r'\b\d{1,2}:\d{2}\b|\b(am|pm|hours|mins?)\b', token, re.IGNORECASE):
                            if data["hours"] == "N/A":
                                data["hours"] = token
                            continue
                            
                        # Check for phone if not already found
                        if data["phone"] == "N/A":
                            digits = re.sub(r'\D', '', token)
                            if 9 <= len(digits) <= 15:
                                if re.search(r'(\+?\d{1,4}[\s\-]?)?(\(?\d{2,4}\)?[\s\-]?)?[\d\s\-]{6,12}\d', token):
                                    data["phone"] = token
                                    continue
                                    
                        # Check for business category
                        if any(kw in token.lower() for kw in ["clinic", "dentist", "hospital", "doctor", "store", "restaurant", "cafe", "agency", "software", "service", "shop"]):
                            if data["business_type"] == "N/A":
                                data["business_type"] = token
                                continue
                                
                        # Check for address
                        lower_token = token.lower()
                        if (
                            len(token) > 5 
                            and data["address"] == "N/A"
                            and not re.search(r'^\d+(\.\d+)?\s*\(\d+\)', token)
                            and not re.search(r'^\d+(\.\d+)?$', token)
                            and not re.search(r'^\(\d+\)$', token)
                            and "review" not in lower_token
                            and "star" not in lower_token
                            and "sponsored" not in lower_token
                            and token != data["phone"]
                            and token != data["business_type"]
                        ):
                            data["address"] = token

        except Exception:
            pass
        return data

    def _extract_data_from_listings(self, listings, max_results: int = None):
        """Extract data from listings with card-first priority and verified detail panel fallback."""
        total = min(len(listings), max_results) if max_results else len(listings)
        log_progress(f"⚙️  Extracting details for up to {total} businesses...")
        
        seen_phones_batch = set()
        seen_names_batch = set()
        
        for idx, listing in enumerate(listings):
            if max_results and len(self.scraped_data) >= max_results:
                break
            try:
                # 1. First extract data directly available on the card
                card_data = self._extract_data_from_card(listing)
                name = card_data.get("name", "N/A").strip()
                lower_name = name.lower()
                
                # Reject invalid names like "Results", "Search Results", etc.
                if (
                    not name
                    or name == "N/A"
                    or len(name) < 2
                    or lower_name in ["results", "search results", "all results", "sponsored", "filter", "filters"]
                    or lower_name.startswith("results for")
                    or lower_name.startswith("showing results")
                ):
                    log_progress(f"  [{idx + 1}/{total}] ⏭️ Skipped - invalid name: {name}")
                    continue
                    
                if lower_name in seen_names_batch:
                    log_progress(f"  [{idx + 1}/{total}] ⏭️ Duplicate name in batch: {name}")
                    continue
                
                merged = {**card_data}
                
                # 2. Only click if card is missing a phone number
                if merged.get("phone") == "N/A":
                    detail_data = self._click_and_extract_listing(listing, expected_name=name)
                    if detail_data:
                        for k, v in detail_data.items():
                            if v and v != "N/A":
                                # Don't overwrite valid card name with generic title
                                if k == "name" and (v.lower() in ["results", "search results"] or len(v) < 2):
                                    continue
                                merged[k] = v
                
                # 3. Check for phone duplication inside this scrape run
                phone = merged.get("phone", "N/A")
                clean_phone = re.sub(r'\D', '', phone) if phone and phone != "N/A" else ""
                if clean_phone and len(clean_phone) >= 7:
                    if clean_phone in seen_phones_batch:
                        log_progress(f"  [{idx + 1}/{total}] ⏭️ Duplicate phone ({phone}) for '{name}' - skipped")
                        continue
                    seen_phones_batch.add(clean_phone)
                
                saved = self._save_record(merged)
                if saved:
                    seen_names_batch.add(lower_name)
                    log_progress(f"  [{idx + 1}/{total}] ✅ {name} | Phone: {phone} | 💾 SAVED")
                else:
                    log_progress(f"  [{idx + 1}/{total}] ⏭️ Duplicate record: {name}")
                    
                time.sleep(0.1)
                
            except Exception as e:
                log_progress(f"  [{idx + 1}/{total}] ⚠️ Error processing listing: {e}")
                time.sleep(0.1)
                continue
    
    def _click_and_extract_listing(self, listing_element, expected_name: str = "") -> dict:
        """Click a listing and extract detailed info with safe timeouts and name matching."""
        try:
            # Scroll element into center view
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", listing_element)
                time.sleep(0.15)
            except Exception:
                pass
            
            # Click the listing
            try:
                listing_element.click()
            except Exception:
                try:
                    link = listing_element.find_element(By.CSS_SELECTOR, "a.hfpxzc")
                    link.click()
                except Exception:
                    self.driver.execute_script("arguments[0].click();", listing_element)
            
            # Safe wait for details panel to render
            time.sleep(self.config.CLICK_PAUSE_TIME)
            try:
                WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1.DUwDvf, div[role='main']"))
                )
            except Exception:
                pass
            
            page_source = self.driver.page_source
            details = self.parser.parse_listing_details(page_source)
            
            # Verify that the parsed detail corresponds to this business
            if expected_name:
                detail_name = details.get("name", "").strip().lower()
                clean_exp = expected_name.strip().lower()
                if detail_name and detail_name != "n/a" and clean_exp not in detail_name and detail_name not in clean_exp:
                    return None
            
            if "/maps/place/" in self.driver.current_url:
                details["place_url"] = self.driver.current_url
                
            return details
            
        except Exception:
            return None
    
    def cleanup(self):
        """Clean up resources."""
        if self.browser_driver:
            try:
                self.browser_driver.quit()
            except Exception:
                pass
    
    def get_scraped_data(self) -> pd.DataFrame:
        """Get the scraped data as a DataFrame."""
        return pd.DataFrame(self.scraped_data)
