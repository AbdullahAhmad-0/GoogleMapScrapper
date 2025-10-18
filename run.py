#!/usr/bin/env python3
"""
Google Maps Scraper - Main Entry Point
A professional web scraper for extracting business information from Google Maps

Usage:
    python run.py

Author: Abdullah Ahmad
Contributors: [Abdullah Ahmad](https://github.com/AbdullahAhmad-0) [Huzaifa Watto](https://github.com/HuzaifaWatto)
Version: 1.0.0
"""

import sys
import os
from scraper import GoogleMapsScraper


def print_banner():
    """Print application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                   🗺️  GOOGLE MAPS SCRAPER 🗺️                   ║
║                         Version 1.0.0                        ║
║             Professional Business Data Extractor             ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def get_user_input():
    """Get search parameters from user."""
    print("🎯 Let's configure your search:")
    print("-" * 50)
    
    city = input("📍 Enter city name: ").strip()
    if not city:
        print("❌ City name cannot be empty!")
        return None, None
    
    niche = input("🏪 Enter business type (e.g., salon, gym, restaurant): ").strip()
    if not niche:
        print("❌ Business type cannot be empty!")
        return None, None
    
    search_query = f"{niche} in {city}"
    
    print(f"\n🔍 Search Query: '{search_query}'")
    confirm = input("✅ Proceed with this search? (y/n): ").strip().lower()
    
    if confirm in ['y', 'yes']:
        return search_query, {"city": city, "niche": niche}
    else:
        print("❌ Search cancelled by user.")
        return None, None


def run_scraper():
    """Main function to run the scraper."""
    try:
        # Get user input
        search_query, search_params = get_user_input()
        if not search_query:
            return False
        
        # Initialize and run scraper
        scraper = GoogleMapsScraper()
        scraper.setup()
        
        # Run the scraping process
        results_df = scraper.scrape(search_query)
        
        # Display final summary
        print("\n" + "="*60)
        print("🎉 SCRAPING COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"📊 Results Summary:")
        print(f"   • City: {search_params['city']}")
        print(f"   • Business Type: {search_params['niche']}")
        print(f"   • Total Leads Found: {len(results_df)}")
        print(f"   • Output File: {scraper.config.get_output_path()}")
        print("="*60)
        
        return True
        
    except KeyboardInterrupt:
        print("\n\n🛑 Scraping interrupted by user.")
        return False
    except Exception as e:
        print(f"\n❌ Fatal error occurred: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("   1. Check your internet connection")
        print("   2. Verify browser installation path in .env file")
        print("   3. Try running with a different browser type")
        print("   4. Check if all dependencies are installed: pip install -r requirements.txt")
        return False


def main():
    """Main entry point."""
    # Print banner
    print_banner()
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("⚠️  Warning: .env file not found!")
        print("   Using default configuration. Create .env file for customization.")
        print()
    
    # Run the scraper
    success = run_scraper()
    
    if success:
        print("\n👋 Thank you for using Google Maps Scraper!")
        input("\nPress Enter to exit...")
    else:
        print("\n💔 Scraping was not completed successfully.")
        input("\nPress Enter to exit...")
        sys.exit(1)


if __name__ == "__main__":
    main()