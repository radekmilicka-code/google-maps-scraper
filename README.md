# 🗺️ Google Maps Scraper

A headless Python scraper that extracts business data from Google Maps — names, categories, ratings, addresses, phone numbers, and websites — and exports the results to **CSV** and **JSON**.

---

## ✨ Features

- **Auto-scroll** — automatically scrolls the results panel to load hundreds of listings
- **Smart wait** — uses `WebDriverWait` instead of fixed sleeps for faster execution
- **Deduplication** — skips duplicate listings based on name + address
- **Cookie banner handling** — automatically dismisses the Google consent dialog
- **Timestamped output** — every run creates a new file, nothing gets overwritten
- **Debug mode** — saves a screenshot if the feed panel cannot be found
- **Dual export** — saves both `.csv` (Excel-ready, UTF-8 BOM) and `.json`

---

## 📦 Requirements

- Python 3.10+
- Google Chrome installed

Install dependencies:

```bash
pip install selenium webdriver-manager pandas
```

> `webdriver-manager` automatically downloads the correct ChromeDriver — no manual setup needed.

---

## 🚀 Quick Start

```bash
git clone https://github.com/your-username/google-maps-scraper
cd google-maps-scraper
pip install selenium webdriver-manager pandas
python gmaps_scraper.py
```

---

## ⚙️ Configuration

Edit the constants at the top of `gmaps_scraper.py`:

| Variable | Default | Description |
|---|---|---|
| `SEARCH_QUERY` | `"kavárny Praha"` | Search term passed to Google Maps |
| `MAX_RESULTS` | `50` | Maximum number of businesses to scrape |
| `SCROLL_PAUSE` | `0.6` | Seconds between scroll steps |
| `CLICK_PAUSE` | `0.3` | Fallback delay if smart wait times out |

Example:

```python
SEARCH_QUERY = "restaurace Brno"
MAX_RESULTS  = 200
```

---

## 📊 Output

Each run produces two timestamped files:

```
gmaps_data_20260310_143022.csv
gmaps_data_20260310_143022.json
```

### Data fields

| Field | Example |
|---|---|
| `name` | Kavárna U Radnice |
| `category` | Café |
| `rating` | 4.7 |
| `address` | Náměstí Míru 12, Praha 2 |
| `phone` | +420 222 345 678 |
| `website` | kavarnauradnice.cz |

### CSV preview

```
name,category,rating,address,phone,website
Kavárna U Radnice,Café,4.7,"Náměstí Míru 12, Praha 2",+420 222 345 678,kavarnauradnice.cz
Restaurant Zlatá Praha,Restaurant,4.5,"Václavské náměstí 47, Praha 1",+420 224 567 890,zlataPraha.cz
```

---

## 🔧 Debugging

If the scraper fails to find the results panel, it saves `debug_screenshot.png` to the project directory. To watch the browser live, comment out the headless flag in `build_driver()`:

```python
# options.add_argument("--headless=new")
```

---

## 🏗️ Project Structure

```
google-maps-scraper/
├── gmaps_scraper.py     # main scraper
├── README.md
├── gmaps_data_*.csv     # output (gitignored)
└── gmaps_data_*.json    # output (gitignored)
```

---

## ⚠️ Disclaimer

This tool is intended for educational and portfolio purposes. Scraping Google Maps may violate [Google's Terms of Service](https://policies.google.com/terms). Use responsibly and at your own risk. For production use cases, consider the [Google Places API](https://developers.google.com/maps/documentation/places/web-service).

---

## 🛠️ Tech Stack

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-4.x-43B02A?style=flat&logo=selenium&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?style=flat&logo=pandas&logoColor=white)
![Chrome](https://img.shields.io/badge/Chrome-Headless-4285F4?style=flat&logo=googlechrome&logoColor=white)
