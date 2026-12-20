"""
HTML Parser for Google Maps listings
Uses BeautifulSoup to extract business information from HTML
"""
import re
from bs4 import BeautifulSoup


class GoogleMapsParser:
    """Parses Google Maps listing HTML using BeautifulSoup."""
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def parse_listing_details(self, page_source):
        """Parse listing details from page HTML using BeautifulSoup."""
        soup = BeautifulSoup(page_source, "html.parser")
        
        # Extract main details using the actual Google Maps structure
        name = self._extract_business_name(soup)
        address = self._extract_address(soup)
        phone = self._extract_phone(soup)
        website = self._extract_website(soup)
        rating = self._extract_rating(soup)
        reviews = self._extract_reviews_count(soup)
        business_type = self._extract_business_type(soup)
        hours = self._extract_hours(soup)
        
        # Extract social media
        socials = self._extract_social_links(soup)
        
        return {
            "name": name,
            "address": address,
            "phone": phone,
            "website": website,
            "rating": rating,
            "reviews": reviews,
            "business_type": business_type,
            "hours": hours,
            "facebook": socials["facebook"],
            "instagram": socials["instagram"],
            "x_twitter": socials["x_twitter"],
            "linkedin": socials["linkedin"]
        }
    
    INVALID_NAMES = {
        "results", "search results", "all results", "sponsored", "filter", "filters", "menu", "directions", "share"
    }

    def _extract_business_name(self, soup):
        """Extract business name from the detailed view structure."""
        try:
            selectors = [
                "h1.DUwDvf.lfPIob",
                "h1.DUwDvf",
                "div[role='main'] h1",
                ".DUwDvf",
                ".qBF1Pd.fontHeadlineSmall",
                ".qBF1Pd",
                "[data-value='Name']",
                ".x3AX1-LfntMc-header-title-title"
            ]
            
            for selector in selectors:
                element = soup.select_one(selector)
                if element:
                    name = element.get_text(strip=True)
                    if name and name != "N/A" and len(name) > 1:
                        lower_name = name.lower()
                        if (
                            lower_name in self.INVALID_NAMES
                            or lower_name.startswith("results for")
                            or lower_name.startswith("showing results")
                        ):
                            continue
                        return name
                        
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_address(self, soup):
        """Extract address from the detailed view structure."""
        try:
            # Try different selectors for address in detailed view
            selectors = [
                "button[data-item-id='address'] .Io6YTe",  # From detailed view
                "button[data-item-id='address']",
                ".Io6YTe.fontBodyMedium.kR99db.fdkmkc",  # Address text
                "[aria-label*='Address:']"
            ]
            
            for selector in selectors:
                element = soup.select_one(selector)
                if element:
                    addr = element.get_text(strip=True)
                    if addr and addr != "N/A" and len(addr) > 5:
                        return addr
            
            # Also try to find address in aria-label
            address_buttons = soup.find_all("button", {"aria-label": True})
            for button in address_buttons:
                aria_label = button.get("aria-label", "")
                if "Address:" in aria_label:
                    # Extract address from aria-label
                    address = aria_label.replace("Address:", "").strip()
                    if address:
                        return address
                        
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_phone(self, soup):
        """Extract phone number strictly from the detail panel's phone buttons (no whole-page regex fallback)."""
        try:
            phone_selectors = [
                "button[data-item-id*='phone:tel:'] .Io6YTe",
                "button[data-item-id*='phone'] .Io6YTe",
                "button[data-item-id*='phone']",
                "button[data-tooltip*='phone'] .Io6YTe",
                "button[data-tooltip*='phone']",
                "a[href^='tel:']",
                "[aria-label*='Phone:']",
                "[aria-label*='phone:']",
                "[aria-label*='Call:']",
                "[data-item-id*='phone']"
            ]
            
            for selector in phone_selectors:
                element = soup.select_one(selector)
                if element:
                    if element.name == "a" and element.get("href", "").startswith("tel:"):
                        tel_val = element["href"].replace("tel:", "").strip()
                        if tel_val:
                            return tel_val
                    phone_text = element.get_text(strip=True)
                    if phone_text and phone_text != "N/A" and len(phone_text) >= 5:
                        return phone_text
            
            # Also try to find phone in aria-label of specific buttons/links
            phone_buttons = soup.find_all(["button", "a"], {"aria-label": True})
            for button in phone_buttons:
                aria_label = button.get("aria-label", "")
                if "phone:" in aria_label.lower() or "call:" in aria_label.lower():
                    # Extract phone from aria-label
                    cleaned = re.sub(r'(?i)(phone|call):\s*', '', aria_label).strip()
                    if cleaned and len(cleaned) >= 5:
                        return cleaned
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_website(self, soup):
        """Extract website URL from the detailed view."""
        try:
            # Try website link in detailed view
            website_selectors = [
                "a[data-item-id='authority']",  # From detailed view
                "a[data-item-id='authority'] .Io6YTe",
                "button[data-item-id='authority'] .Io6YTe"
            ]
            
            for selector in website_selectors:
                element = soup.select_one(selector)
                if element:
                    if element.name == "a":
                        href = element.get("href", "")
                        if href and "google.com/maps" not in href:
                            return href
                    else:
                        website_text = element.get_text(strip=True)
                        if website_text and website_text != "N/A":
                            if not website_text.startswith("http"):
                                website_text = "http://" + website_text
                            return website_text
            
            # Fallback to general link search
            links = soup.find_all("a", href=True)
            for link in links:
                href = link.get("href", "")
                text = link.get_text(strip=True).lower()
                
                # Check for website link or external URL
                if "website" in text or ("http" in href and "google.com/maps" not in href and "facebook.com" not in href):
                    return href
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_rating(self, soup):
        """Extract rating from the detailed view structure."""
        try:
            # Look for rating in detailed view
            rating_selectors = [
                ".F7nice span[aria-hidden='true']",
                ".skqShb .F7nice span",
                "span.MW4etd",
                "span.ZkrAhe",
                "span[aria-label*='stars']"
            ]
            
            for selector in rating_selectors:
                element = soup.select_one(selector)
                if element:
                    if "aria-label" in element.attrs:
                        aria_label = element.get("aria-label", "")
                        if "stars" in aria_label.lower():
                            return aria_label.strip()
                    else:
                        rating_text = element.get_text(strip=True)
                        if rating_text and rating_text.replace(".", "").isdigit():
                            return f"{rating_text} stars"
            
            # Alternative: look for rating in aria-label of spans
            rating_spans = soup.find_all("span", {"aria-label": True})
            for span in rating_spans:
                aria_label = span.get("aria-label", "")
                if "stars" in aria_label.lower():
                    return aria_label.strip()
                    
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_reviews_count(self, soup):
        """Extract review count from detailed view."""
        try:
            # Look for review count in detailed view
            review_selectors = [
                "span[aria-label*='reviews']",
                ".F7nice span[aria-label*='reviews']",
                ".F7nice span:last-child",
                "span.UY7F9",
                "button.GQjSyb span"
            ]
            
            for selector in review_selectors:
                element = soup.select_one(selector)
                if element:
                    if "aria-label" in element.attrs:
                        aria_label = element.get("aria-label", "")
                        if "reviews" in aria_label.lower():
                            # Extract number from aria-label
                            numbers = re.findall(r'\d+', aria_label)
                            if numbers:
                                return f"({numbers[0]})"
                    else:
                        review_text = element.get_text(strip=True)
                        if "review" in review_text.lower():
                            return review_text
                            
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_business_type(self, soup):
        """Extract business type from detailed view."""
        try:
            # Look for business type in detailed view
            type_selectors = [
                "button.DkEaL",  # From detailed view "Gym" button
                ".skqShb button",
                ".LBgpqf button"
            ]
            
            for selector in type_selectors:
                element = soup.select_one(selector)
                if element:
                    business_type = element.get_text(strip=True)
                    if business_type and business_type.lower() not in ['overview', 'reviews', 'about']:
                        return business_type
                        
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_hours(self, soup):
        """Extract business hours from detailed view."""
        try:
            # Look for hours in detailed view
            hours_selectors = [
                ".ZDu9vd span",  # From detailed view hours
                ".o0Svhf .ZDu9vd",
                "[aria-label*='Open']",
                "[aria-label*='Closed']"
            ]
            
            for selector in hours_selectors:
                element = soup.select_one(selector)
                if element:
                    hours_text = element.get_text(strip=True)
                    if any(keyword in hours_text.lower() for keyword in ['open', 'closed', 'closes', 'am', 'pm']):
                        return hours_text
                        
        except Exception:
            pass
        
        return "N/A"
    
    def _extract_text_from_soup(self, soup, selector, attr=None):
        """Extract text or attribute from soup element."""
        try:
            element = soup.select_one(selector)
            if element is None:
                return "N/A"
            
            if attr:
                value = element.get(attr, "").strip()
            else:
                value = element.get_text(strip=True)
            
            return value if value else "N/A"
        except Exception:
            return "N/A"

    def _extract_social_links(self, soup):
        """Extract social media links."""
        social_links = {
            "facebook": "N/A",
            "instagram": "N/A",
            "x_twitter": "N/A",
            "linkedin": "N/A"
        }
        
        try:
            links = soup.find_all("a", href=True)
            for link in links:
                href = link.get("href", "")
                
                if "facebook.com" in href and social_links["facebook"] == "N/A":
                    social_links["facebook"] = href
                elif "instagram.com" in href and social_links["instagram"] == "N/A":
                    social_links["instagram"] = href
                elif ("x.com" in href or "twitter.com" in href) and social_links["x_twitter"] == "N/A":
                    social_links["x_twitter"] = href
                elif "linkedin.com" in href and social_links["linkedin"] == "N/A":
                    social_links["linkedin"] = href
        except Exception:
            pass
        
        return social_links