"""
Google Maps Scraper Package
A professional web scraper for extracting business information from Google Maps

Classes:
    - GoogleMapsScraper: Main scraper class
    - BrowserDriver: Browser management
    - GoogleMapsParser: HTML parsing with BeautifulSoup
    - Config: Configuration management

Usage:
    from scraper import GoogleMapsScraper
    
    scraper = GoogleMapsScraper()
    scraper.setup()
    results = scraper.scrape("restaurants in New York")
"""

__version__ = "1.0.0"
__author__ = "Abdullah Ahmad"
__description__ = "Professional Google Maps Business Data Scraper"

# Import main classes for easy access
from .scraper import GoogleMapsScraper
from .browser_driver import BrowserDriver
from .parser import GoogleMapsParser
from .config import Config

__all__ = [
    "GoogleMapsScraper",
    "BrowserDriver", 
    "GoogleMapsParser",
    "Config"
]