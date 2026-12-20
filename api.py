"""JSON bridge for the Lead CRM backend."""
import argparse
import contextlib
import io
import json
import os
import sys
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    SessionNotCreatedException,
    NoSuchDriverException,
    UnknownMethodException,
)

# Configure unbuffered I/O so Node.js receives progress lines immediately
try:
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass

from scraper import GoogleMapsScraper, log_progress


def main():
    parser = argparse.ArgumentParser(description="Google Maps Scraper API Bridge for Lead CRM")
    parser.add_argument("--query", required=True, help="Search query (e.g. 'Dental Clinic in Lahore')")
    parser.add_argument("--max-results", type=int, default=20, help="Maximum number of leads to collect")
    parser.add_argument("--max-scrolls", type=int, default=10, help="Number of feed scroll iterations")
    parser.add_argument("--output-file", default=None, help="Optional output JSON file path")
    parser.add_argument("--headless", type=str, default=None, help="Override headless mode ('true' or 'false')")
    args = parser.parse_args()

    # Pass headless argument to environment if explicitly specified
    if args.headless is not None:
        os.environ["SCRAPER_HEADLESS"] = args.headless
        os.environ["HEADLESS"] = args.headless

    scraper = None
    try:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            scraper = GoogleMapsScraper()
            scraper.setup()
            records_df = scraper.scrape(args.query, args.max_results, args.max_scrolls)

        # Convert DataFrame to JSON (natively encodes NaNs as nulls)
        json_str = records_df.to_json(orient="records")

        if args.output_file:
            try:
                with open(args.output_file, "w", encoding="utf-8") as f:
                    f.write(json_str)
            except Exception:
                pass

        # Print JSON output delimited by markers for reliable stream parsing by Node.js
        sys.stdout.write("\n__JSON_START__\n")
        sys.stdout.write(json_str)
        sys.stdout.write("\n__JSON_END__\n")
        sys.stdout.flush()
        sys.stderr.flush()

    except TimeoutException as e:
        clean_msg = (
            f"Google Maps timed out while searching for '{args.query}'. "
            "The page took too long to load or search results were not found. "
            "Try setting SCRAPER_HEADLESS=false in backend/.env to inspect the browser visually, "
            "or verify your network connectivity."
        )
        log_progress(f"⚠️ {clean_msg}")
        error_payload = json.dumps({
            "success": False,
            "error": clean_msg,
            "errorType": "TimeoutException",
            "statusCode": 504,
        })
        sys.stdout.write(f"\n__JSON_START__\n{error_payload}\n__JSON_END__\n")
        sys.stdout.flush()
        sys.stderr.flush()
        sys.exit(0)

    except (UnknownMethodException, WebDriverException) as e:
        raw_err = str(e).strip()
        first_line = raw_err.splitlines()[0] if raw_err else "WebDriverException"
        err_lower = raw_err.lower()

        if "unknown command" in err_lower:
            clean_msg = (
                f"WebDriver protocol error (unknown command): {first_line}. "
                "The ChromeDriver version clashed with the installed Google Chrome version on this system. "
                "Please verify that Google Chrome is up to date."
            )
        elif "session not created" in err_lower or "version" in err_lower:
            clean_msg = (
                f"Browser session initialization error: {first_line}. "
                "Please ensure Google Chrome is installed and updated."
            )
        else:
            clean_msg = (
                f"Browser driver error: {first_line}. "
                "Please ensure Google Chrome is installed and updated. "
                "You can also set SCRAPER_HEADLESS=false in backend/.env to run in visible mode."
            )

        log_progress(f"⚠️ {clean_msg}")
        error_payload = json.dumps({
            "success": False,
            "error": clean_msg,
            "errorType": type(e).__name__,
            "statusCode": 502,
        })
        sys.stdout.write(f"\n__JSON_START__\n{error_payload}\n__JSON_END__\n")
        sys.stdout.flush()
        sys.stderr.flush()
        sys.exit(0)

    except Exception as e:
        clean_msg = f"Scraping process error: {str(e)}"
        log_progress(f"⚠️ {clean_msg}")
        error_payload = json.dumps({
            "success": False,
            "error": clean_msg,
            "errorType": type(e).__name__,
            "statusCode": 500,
        })
        sys.stdout.write(f"\n__JSON_START__\n{error_payload}\n__JSON_END__\n")
        sys.stdout.flush()
        sys.stderr.flush()
        sys.exit(0)

    finally:
        if scraper:
            try:
                scraper.cleanup()
            except Exception:
                pass


if __name__ == "__main__":
    main()
