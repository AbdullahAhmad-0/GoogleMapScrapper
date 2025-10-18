"""
Browser Driver Manager
Handles browser initialization and WebDriver setup
"""
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from webdriver_manager.firefox import GeckoDriverManager


class BrowserDriver:
    """Manages browser driver initialization and configuration."""
    
    def __init__(self, config):
        """Initialize with configuration."""
        self.config = config
        self.driver = None
        self.wait = None
    
    def setup_driver(self):
        """Initialize and configure browser driver with auto-driver management."""
        print(f"🚀 Setting up {self.config.BROWSER_TYPE} browser...")
        
        if self.config.BROWSER_TYPE == "brave":
            driver_service, options = self._setup_brave()
        elif self.config.BROWSER_TYPE == "chrome":
            driver_service, options = self._setup_chrome()
        elif self.config.BROWSER_TYPE == "edge":
            driver_service, options = self._setup_edge()
        elif self.config.BROWSER_TYPE == "firefox":
            driver_service, options = self._setup_firefox()
        else:
            raise ValueError(f"Unsupported browser type: {self.config.BROWSER_TYPE}")
        
        # Apply common options
        self._apply_common_options(options)
        
        # Create driver
        self.driver = self._create_driver(driver_service, options)
        self.wait = WebDriverWait(self.driver, self.config.WAIT_TIMEOUT)
        
        # Remove automation indicators
        self._remove_automation_indicators()
        
        print(f"✅ {self.config.BROWSER_TYPE.title()} browser initialized successfully")
        return self.driver, self.wait
    
    def _setup_brave(self):
        """Setup Brave browser (uses Chrome driver)."""
        options = webdriver.ChromeOptions()
        if os.path.exists(self.config.BRAVE_PATH):
            options.binary_location = self.config.BRAVE_PATH
        else:
            print(f"⚠️  Brave not found at {self.config.BRAVE_PATH}, using default Chrome")
        
        service = Service(ChromeDriverManager().install())
        return service, options
    
    def _setup_chrome(self):
        """Setup Chrome browser."""
        options = webdriver.ChromeOptions()
        service = Service(ChromeDriverManager().install())
        return service, options
    
    def _setup_edge(self):
        """Setup Edge browser."""
        options = webdriver.EdgeOptions()
        service = Service(EdgeChromiumDriverManager().install())
        return service, options
    
    def _setup_firefox(self):
        """Setup Firefox browser."""
        options = webdriver.FirefoxOptions()
        service = Service(GeckoDriverManager().install())
        return service, options
    
    def _apply_common_options(self, options):
        """Apply common browser options."""
        if not self.config.HEADLESS:
            if hasattr(options, 'add_argument'):
                options.add_argument("--start-maximized")
        else:
            options.add_argument("--headless")
            options.add_argument(f"--window-size={self.config.WINDOW_SIZE}")
        
        # Common Chrome/Edge options
        if hasattr(options, 'add_experimental_option'):
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--no-sandbox")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)
    
    def _create_driver(self, service, options):
        """Create the appropriate driver instance."""
        if self.config.BROWSER_TYPE in ["brave", "chrome"]:
            return webdriver.Chrome(service=service, options=options)
        elif self.config.BROWSER_TYPE == "edge":
            return webdriver.Edge(service=service, options=options)
        elif self.config.BROWSER_TYPE == "firefox":
            return webdriver.Firefox(service=service, options=options)
    
    def _remove_automation_indicators(self):
        """Remove automation detection indicators."""
        if self.driver:
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
    
    def quit(self):
        """Close the browser driver."""
        if self.driver:
            self.driver.quit()
            print("🛑 Browser closed")