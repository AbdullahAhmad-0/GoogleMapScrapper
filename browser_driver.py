"""
Browser Driver Manager
Handles browser initialization and WebDriver setup with cached driver priority
and eager page load strategy to eliminate network hanging
"""
import os
import sys
import re
import socket
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from webdriver_manager.firefox import GeckoDriverManager


def log_progress(msg: str):
    """Write driver progress directly to stderr."""
    sys.stderr.write(f"{msg}\n")
    sys.stderr.flush()


class BrowserDriver:
    """Manages browser driver initialization and configuration."""
    
    def __init__(self, config):
        """Initialize with configuration."""
        self.config = config
        self.driver = None
        self.wait = None
    
    def setup_driver(self):
        """Initialize and configure browser driver with auto-driver management."""
        mode_str = "Headless" if self.config.HEADLESS else "Visible"
        log_progress(f"🚀 Initializing {self.config.BROWSER_TYPE.title()} browser ({mode_str} mode)...")
        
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
        
        # Apply common options (including eager page load strategy and capability sanitization)
        self._apply_common_options(options)
        
        # In Windows, hide the background chromedriver.exe console window (CREATE_NO_WINDOW = 0x08000000)
        if os.name == "nt" and driver_service:
            try:
                driver_service.creation_flags = 0x08000000
            except Exception:
                pass
        
        # Create driver with resilient multi-tier fallback
        self.driver = self._create_driver(driver_service, options)
        
        # Set eager page load timeout (30 seconds) so background map assets don't hang driver.get()
        try:
            self.driver.set_page_load_timeout(30)
            self.driver.set_script_timeout(20)
        except Exception:
            pass
            
        self.wait = WebDriverWait(self.driver, self.config.WAIT_TIMEOUT)
        
        # Remove automation detection indicators safely
        self._remove_automation_indicators()
        
        log_progress(f"✅ {self.config.BROWSER_TYPE.title()} browser ready ({mode_str} mode)")
        return self.driver, self.wait

    def _detect_chrome_version(self):
        """Detect the installed Google Chrome version dynamically without hardcoded values."""
        # 1. Try webdriver-manager's OperationSystemManager
        try:
            from webdriver_manager.core.os_manager import OperationSystemManager, ChromeType
            osm = OperationSystemManager()
            version = osm.get_browser_version_from_os(ChromeType.GOOGLE)
            if version:
                return str(version).strip()
        except Exception:
            pass

        # 2. Check standard installation folders on Windows
        if os.name == "nt":
            chrome_dirs = [
                os.getenv("CHROME_PATH"),
                r"C:\Program Files\Google\Chrome\Application",
                r"C:\Program Files (x86)\Google\Chrome\Application",
                os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application"),
                os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application"),
            ]
            for cdir in chrome_dirs:
                if cdir:
                    base = os.path.dirname(cdir) if cdir.lower().endswith(".exe") else cdir
                    if os.path.exists(base):
                        try:
                            for item in os.listdir(base):
                                if re.match(r"^\d+(\.\d+)+$", item):
                                    return item
                        except Exception:
                            continue

        # 3. On Unix/macOS, check CLI binary output
        try:
            import subprocess
            for bin_name in ["google-chrome", "chrome", "chromium", "google-chrome-stable"]:
                try:
                    out = subprocess.check_output([bin_name, "--version"], stderr=subprocess.DEVNULL)
                    match = re.search(r"(\d+(\.\d+)+)", out.decode("utf-8", errors="ignore"))
                    if match:
                        return match.group(1)
                except Exception:
                    continue
        except Exception:
            pass

        return None
    
    def _find_cached_chromedriver(self, target_version=None):
        """Find cached ChromeDriver in ~/.wdm matching the installed browser major version."""
        try:
            import zipfile
            user_home = os.path.expanduser("~")
            wdm_dir = os.path.join(user_home, ".wdm", "drivers", "chromedriver")
            if not os.path.exists(wdm_dir):
                return None

            major_version = target_version.split(".")[0] if target_version else None

            candidates = []
            for root, _, files in os.walk(wdm_dir):
                # Verify any cached zip files are properly extracted if the executable is missing or corrupted
                for file in files:
                    if file.lower().endswith(".zip") and "chromedriver" in file.lower():
                        zip_path = os.path.join(root, file)
                        try:
                            with zipfile.ZipFile(zip_path, "r") as z:
                                for zinfo in z.infolist():
                                    fname = zinfo.filename.lower()
                                    if fname.endswith("chromedriver.exe") or (not fname.endswith(".zip") and fname.endswith("chromedriver")):
                                        target_exe = os.path.join(root, zinfo.filename)
                                        # If binary is missing or less than 5MB (corrupted stub), re-extract from zip
                                        if not os.path.exists(target_exe) or os.path.getsize(target_exe) < 5 * 1024 * 1024:
                                            z.extract(zinfo, root)
                        except Exception:
                            pass

                for file in files:
                    if file.lower() in ("chromedriver.exe", "chromedriver"):
                        full_path = os.path.join(root, file)
                        # Valid ChromeDriver binary must be at least 5MB
                        if os.path.exists(full_path) and os.path.getsize(full_path) > 5 * 1024 * 1024:
                            match = re.search(r"(\d+(\.\d+)+)", full_path)
                            ver_str = match.group(1) if match else "0"
                            candidates.append((ver_str, full_path))

            if not candidates:
                return None

            # Prioritize matching exact major version (e.g. 158 with Chrome 158)
            if major_version:
                matching = [c for c in candidates if c[0].split(".")[0] == major_version]
                if matching:
                    matching.sort(
                        key=lambda x: [int(n) for n in re.findall(r"\d+", x[0])],
                        reverse=True
                    )
                    return matching[0][1]

            # If no major version specified, take highest available version
            candidates.sort(
                key=lambda x: [int(n) for n in re.findall(r"\d+", x[0])],
                reverse=True
            )
            return candidates[0][1]
        except Exception:
            pass
        return None

    def _setup_brave(self):
        """Setup Brave browser (uses Chrome driver)."""
        options = webdriver.ChromeOptions()
        if os.path.exists(self.config.BRAVE_PATH):
            options.binary_location = self.config.BRAVE_PATH
        else:
            log_progress(f"⚠️  Brave not found at {self.config.BRAVE_PATH}, using default Chrome")
        
        chrome_version = self._detect_chrome_version()
        service = None
        cached = self._find_cached_chromedriver(chrome_version)
        if cached:
            log_progress(f"⚡ Using local version-matched ChromeDriver for Brave: {cached}")
            service = Service(cached)
        else:
            try:
                socket.setdefaulttimeout(8.0)
                driver_path = (
                    ChromeDriverManager(driver_version=chrome_version).install()
                    if chrome_version
                    else ChromeDriverManager().install()
                )
                service = Service(driver_path)
            except Exception:
                service = Service()
            
        return service, options
    
    def _setup_chrome(self):
        """Setup Chrome browser with dynamic version-matched driver resolution."""
        options = webdriver.ChromeOptions()
        
        # Check standard Chrome binary locations on Windows
        chrome_paths = [
            os.getenv("CHROME_PATH"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ]
        for p in chrome_paths:
            if p and os.path.exists(p):
                options.binary_location = p
                break

        # Detect installed Chrome version dynamically
        chrome_version = self._detect_chrome_version()
        if chrome_version:
            log_progress(f"🔎 Detected Google Chrome version: {chrome_version}")
                
        service = None
        # 1. Primary check: Use locally cached ChromeDriver matching Chrome's major version
        cached = self._find_cached_chromedriver(chrome_version)
        if cached and os.path.exists(cached):
            log_progress(f"⚡ Using local version-matched ChromeDriver: {cached}")
            try:
                service = Service(cached)
            except Exception as e:
                log_progress(f"⚠️ Could not load cached driver ({e}), falling back...")
                service = None
                
        # 2. Secondary fallback: Resolve via ChromeDriverManager matching detected version with 8s timeout
        if not service:
            try:
                log_progress("🌐 Resolving ChromeDriver via ChromeDriverManager (8s timeout)...")
                socket.setdefaulttimeout(8.0)
                if chrome_version:
                    driver_path = ChromeDriverManager(driver_version=chrome_version).install()
                else:
                    driver_path = ChromeDriverManager().install()
                service = Service(driver_path)
            except Exception as e:
                log_progress(f"⚠️ ChromeDriverManager skipped or timed out ({e}). Using standard Service().")
                service = Service()
                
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

    def _sanitize_options(self, options):
        """Ensure unsupported capabilities or command flags are stripped before initializing driver."""
        # 1. Strip deprecated experimental options that trigger W3C/protocol errors
        if hasattr(options, "experimental_options") and isinstance(options.experimental_options, dict):
            # useAutomationExtension was deprecated in W3C mode and causes unknown command / protocol issues
            options.experimental_options.pop("useAutomationExtension", None)

        # 2. Strip legacy JSON Wire Protocol keys from capabilities if present
        legacy_keys = [
            "chromeOptions",
            "version",
            "platform",
            "javascriptEnabled",
            "takesScreenshot",
            "handlesAlerts",
            "cssSelectorsEnabled",
            "nativeEvents",
            "rotatable",
        ]
        if hasattr(options, "_caps") and isinstance(options._caps, dict):
            for k in legacy_keys:
                options._caps.pop(k, None)

        return options
    
    def _apply_common_options(self, options):
        """Apply common browser options including eager page load and stability flags."""
        # CRITICAL FIX: Eager page load strategy prevents driver.get() from hanging on
        # endless background Google Maps tile, satellite, and telemetry requests!
        options.page_load_strategy = "eager"

        if not self.config.HEADLESS:
            if hasattr(options, 'add_argument'):
                options.add_argument("--start-maximized")
        else:
            options.add_argument("--headless=new")
            options.add_argument(f"--window-size={self.config.WINDOW_SIZE}")
        
        # Anti-detection and stability flags
        if hasattr(options, 'add_argument'):
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-gpu")
            options.add_argument("--disable-extensions")
            options.add_argument("--disable-infobars")
            options.add_argument("--disable-notifications")
            options.add_argument("--lang=en-US,en")
            options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
            
        if hasattr(options, 'add_experimental_option'):
            options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
            # Note: Do NOT add useAutomationExtension: False as modern W3C drivers reject it
            options.add_experimental_option("prefs", {
                "intl.accept_languages": "en,en_US",
                "profile.default_content_setting_values.notifications": 2,
                "profile.default_content_setting_values.geolocation": 2,
            })
            
        self._sanitize_options(options)
    
    def _create_driver(self, service, options):
        """Create the appropriate driver instance with multi-tier fallback for resilience."""
        if self.config.BROWSER_TYPE in ["brave", "chrome"]:
            try:
                return webdriver.Chrome(service=service, options=options)
            except Exception as e:
                err_str = str(e).lower()
                log_progress(f"⚠️ Primary ChromeDriver launch failed ({e}). Retrying with safe fallback...")
                try:
                    # Fallback 1: Service() without path (Selenium's built-in Selenium Manager)
                    fallback_service = Service()
                    if os.name == "nt":
                        try:
                            fallback_service.creation_flags = 0x08000000
                        except Exception:
                            pass
                    return webdriver.Chrome(service=fallback_service, options=options)
                except Exception as e2:
                    log_progress(f"⚠️ Service fallback failed ({e2}). Retrying with default webdriver.Chrome()...")
                    return webdriver.Chrome(options=options)
        elif self.config.BROWSER_TYPE == "edge":
            return webdriver.Edge(service=service, options=options)
        elif self.config.BROWSER_TYPE == "firefox":
            return webdriver.Firefox(service=service, options=options)
    
    def _remove_automation_indicators(self):
        """Remove automation detection indicators via script & CDP safely."""
        if not self.driver:
            return
            
        try:
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
        except Exception as e:
            log_progress(f"ℹ️ Note: navigator.webdriver override skipped ({e})")
            
        try:
            self.driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {
                    "source": """
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        });
                        window.chrome = {
                            runtime: {},
                        };
                    """
                }
            )
        except Exception as e:
            # execute_cdp_cmd may raise 'unknown command' on unsupported sessions; safe to suppress
            log_progress(f"ℹ️ Note: CDP script injection skipped ({e})")
    
    def quit(self):
        """Close the browser driver cleanly."""
        if self.driver:
            try:
                self.driver.quit()
                log_progress("🛑 Browser closed")
            except Exception:
                pass
            finally:
                self.driver = None
