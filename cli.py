#!/usr/bin/env python3
"""
Google Maps Scraper - Command Line Interface
Quick CLI version for advanced users

Usage:
    python cli.py "restaurants in New York"
    python cli.py "gyms in Los Angeles" --output custom_results.csv
"""

import argparse
import sys
from scraper import GoogleMapsScraper


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Google Maps Scraper - Extract business data from Google Maps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py "restaurants in New York"
  python cli.py "salons in Chicago" --output chicago_salons.csv
  python cli.py "gyms in Los Angeles" --browser chrome
        """
    )
    
    parser.add_argument(
        "query",
        help="Search query (e.g., 'restaurants in New York')"
    )
    
    parser.add_argument(
        "--output", "-o",
        help="Output filename (default: from .env config)",
        default=None
    )
    
    parser.add_argument(
        "--browser", "-b",
        help="Browser type (chrome, brave, edge, firefox)",
        choices=["chrome", "brave", "edge", "firefox"],
        default=None
    )
    
    parser.add_argument(
        "--headless",
        help="Run in headless mode (no UI)",
        action="store_true"
    )
    
    parser.add_argument(
        "--scroll",
        help="Number of scroll iterations",
        type=int,
        default=None
    )
    
    return parser.parse_args()


def run_cli_scraper(args):
    """Run scraper with CLI arguments."""
    try:
        # Initialize scraper
        scraper = GoogleMapsScraper()
        
        # Override config with CLI arguments if provided
        if args.browser:
            scraper.config.BROWSER_TYPE = args.browser.lower()
        
        if args.headless:
            scraper.config.HEADLESS = True
        
        if args.scroll:
            scraper.config.SCROLL_ITERATIONS = args.scroll
        
        if args.output:
            scraper.config.OUTPUT_FILENAME = args.output
        
        # Setup and run scraper
        scraper.setup()
        results_df = scraper.scrape(args.query)
        
        print(f"\n✅ CLI scraping completed! Found {len(results_df)} leads.")
        return True
        
    except Exception as e:
        print(f"❌ CLI scraping failed: {e}")
        return False


def main():
    """Main CLI entry point."""
    args = parse_arguments()
    
    print("🚀 Google Maps Scraper CLI")
    print(f"📝 Query: {args.query}")
    
    success = run_cli_scraper(args)
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()