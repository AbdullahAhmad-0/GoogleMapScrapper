"""
Configuration class for Google Maps Scraper
Handles environment variables and application settings
"""
import os
from dotenv import load_dotenv


class Config:
    """Configuration class to manage all application settings."""
    
    def __init__(self):
        """Initialize configuration by loading environment variables."""
        load_dotenv()
        self._load_browser_config()
        self._load_scraping_config()
        self._load_output_config()
    
    def _load_browser_config(self):
        """Load browser-related configuration."""
        self.BRAVE_PATH = os.getenv("BRAVE_PATH", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        self.BROWSER_TYPE = os.getenv("BROWSER_TYPE", "chrome").lower()
        # Support both SCRAPER_HEADLESS (from backend/.env) and HEADLESS (from scraper .env)
        headless_env = os.getenv("SCRAPER_HEADLESS", os.getenv("HEADLESS", "false")).lower()
        self.HEADLESS = headless_env in ("true", "1", "yes")
        self.WINDOW_SIZE = os.getenv("WINDOW_SIZE", "1920,1080")
        # Default to hl=en so Maps UI, buttons, and popups are consistently in English
        self.MAPS_URL = os.getenv("MAPS_URL", "https://www.google.com/maps?hl=en")
    
    def _load_scraping_config(self):
        """Load scraping-related configuration."""
        # Increased default wait timeout from 15s to 30s to prevent premature TimeoutException
        self.WAIT_TIMEOUT = int(os.getenv("WAIT_TIMEOUT", 30))
        self.SCROLL_PAUSE_TIME = float(os.getenv("SCROLL_PAUSE_TIME", 2.0))
        self.CLICK_PAUSE_TIME = float(os.getenv("CLICK_PAUSE_TIME", 1.5))
        self.SCROLL_ITERATIONS = int(os.getenv("SCROLL_ITERATIONS", 15))
    
    def _load_output_config(self):
        """Load output-related configuration."""
        self.OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER", "output")
        self.OUTPUT_FILENAME = os.getenv("OUTPUT_FILENAME", "leads_extended.csv")
    
    def get_output_path(self):
        """Get the full output file path."""
        return os.path.join(self.OUTPUT_FOLDER, self.OUTPUT_FILENAME)
    
    def validate_config(self):
        """Validate configuration settings."""
        if self.BROWSER_TYPE not in ["chrome", "brave", "edge", "firefox"]:
            raise ValueError(f"Unsupported browser type: {self.BROWSER_TYPE}")
        
        if self.WAIT_TIMEOUT <= 0:
            raise ValueError("WAIT_TIMEOUT must be positive")
        
        if self.SCROLL_ITERATIONS <= 0:
            raise ValueError("SCROLL_ITERATIONS must be positive")

        if not self.MAPS_URL:
            raise ValueError("MAPS_URL must be configured")
        
        return True
