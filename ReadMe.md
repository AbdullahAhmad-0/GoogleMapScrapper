# 🗺️ Google Maps Scraper

A professional, object-oriented web scraper for extracting business information from Google Maps using Selenium and BeautifulSoup.

## 🚀 Features

- **Professional OOP Architecture** - Clean, maintainable code structure
- **Multiple Browser Support** - Chrome, Brave, Edge, Firefox
- **Auto WebDriver Management** - No manual driver downloads needed
- **BeautifulSoup Parsing** - Clean, efficient HTML parsing
- **Environment Configuration** - Easy settings management via `.env`
- **Duplicate Detection** - Automatic deduplication of results
- **Social Media Links** - Extracts Facebook, Instagram, X/Twitter, LinkedIn
- **CLI Interface** - Command-line interface for advanced users
- **Error Handling** - Robust error handling and recovery

## 📁 Project Structure

```
GoogleMapScrapper/
├── run.py              # 🎯 Main entry point (GUI-style)
├── cli.py              # 💻 Command-line interface
├── scraper.py          # 🕷️ Main scraper class
├── browser_driver.py   # 🌐 Browser management
├── parser.py           # 📄 HTML parsing with BeautifulSoup
├── config.py           # ⚙️ Configuration management
├── .env                # 🔧 Environment variables
├── requirements.txt    # 📦 Dependencies
├── main_old.py         # 📋 Old monolithic version (backup)
└── output/             # 📊 Generated CSV files
```

## 📦 Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd GoogleMapScrapper
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure settings** (optional):
   Edit `.env` file to customize browser, paths, and scraping settings.

## 🎯 Usage

### Interactive Mode (Recommended)
```bash
python run.py
```

### Command Line Interface
```bash
# Basic usage
python cli.py "restaurants in New York"

# Custom output file
python cli.py "salons in Chicago" --output chicago_salons.csv

# Different browser
python cli.py "gyms in Los Angeles" --browser chrome

# Headless mode
python cli.py "cafes in Seattle" --headless

# Custom scroll iterations
python cli.py "hotels in Miami" --scroll 20
```

### Programmatic Usage
```python
from scraper import GoogleMapsScraper

# Initialize scraper
scraper = GoogleMapsScraper()
scraper.setup()

# Run scraping
results = scraper.scrape("restaurants in New York")
print(f"Found {len(results)} businesses")

# Clean up
scraper.cleanup()
```

## ⚙️ Configuration (.env)

```env
# Browser Settings
BROWSER_TYPE=chrome              # chrome, brave, edge, firefox
BRAVE_PATH=C:\Program Files\...  # Path to Brave browser
HEADLESS=false                   # Run without UI

# Scraping Settings
WAIT_TIMEOUT=15                  # Element wait timeout
SCROLL_ITERATIONS=15             # Number of scroll iterations
SCROLL_PAUSE_TIME=2              # Pause between scrolls
CLICK_PAUSE_TIME=1.5             # Pause after clicking

# Output Settings
OUTPUT_FOLDER=output             # Output directory
OUTPUT_FILENAME=leads_extended.csv  # Output filename
```

## 📊 Output Format

The scraper generates CSV files with the following columns:

| Column | Description |
|--------|-------------|
| Name | Business name |
| Address | Full address |
| Phone | Phone number |
| Website | Official website URL |
| Rating | Google rating (e.g., "4.5 stars") |
| ReviewCount | Number of reviews |
| Facebook | Facebook page URL |
| Instagram | Instagram profile URL |
| X/Twitter | X/Twitter profile URL |
| LinkedIn | LinkedIn page URL |

## 🧩 Class Architecture

### `GoogleMapsScraper`
- Main orchestrator class
- Manages the complete scraping workflow
- Handles navigation, scrolling, and data collection

### `BrowserDriver`
- Browser initialization and management
- Auto WebDriver management
- Multi-browser support

### `GoogleMapsParser`
- HTML parsing using BeautifulSoup
- Business data extraction
- Social media link detection

### `Config`
- Environment variable management
- Configuration validation
- Settings centralization

## 🛠️ Troubleshooting

### Common Issues

1. **Browser not found:**
   - Update `BRAVE_PATH` in `.env` file
   - Try different `BROWSER_TYPE`

2. **Slow performance:**
   - Reduce `SCROLL_ITERATIONS`
   - Increase `SCROLL_PAUSE_TIME`

3. **Missing dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Access denied:**
   - Use VPN if blocked
   - Try `--headless` mode
   - Switch browsers

## 🔧 Development

### Adding New Features
1. Create new class in separate file
2. Import in `__init__.py`
3. Integrate with main `GoogleMapsScraper`

### Testing
```bash
# Test with small query first
python cli.py "coffee shops in downtown" --scroll 3
```

## 📝 License

This project is for educational purposes. Please respect Google's Terms of Service and robots.txt.

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new features
4. Submit pull request

## 📞 Support

For issues and questions:
- Create GitHub issue
- Check troubleshooting section
- Review configuration settings

## Authors

* **Abdullah Ahmad** (<https://github.com/AbdullahAhmad-0>)
* **Huzaifa Watto** (<https://github.com/HuzaifaWatto>)

---

**Made with ❤️ for the developer community**