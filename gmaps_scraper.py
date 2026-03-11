
"""
Google Maps Scraper
====================
Požadavky:
    pip install selenium webdriver-manager pandas

Spuštění:
    python gmaps_scraper.py
"""

import time
import csv
import json
import pandas as pd
from dataclasses import dataclass, fields, asdict
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager


# ── Konfigurace ────────────────────────────────────────────────────────────────

SEARCH_QUERY  = "kavárny Praha VOdičkova"   # co hledáme
MAX_RESULTS   = 50                # maximální počet firem
from datetime import datetime
_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_CSV    = f"gmaps_data_{_ts}.csv"
OUTPUT_JSON   = f"gmaps_data_{_ts}.json"
SCROLL_PAUSE  = 0.6               # sekund mezi scrolly
CLICK_PAUSE   = 0.3               # sekund po kliknutí na firmu


# ── Datová třída pro jednu firmu ───────────────────────────────────────────────

@dataclass
class Business:
    name:     str            = ""
    category: str            = ""
    rating:   Optional[str]  = None
    address:  Optional[str]  = None
    phone:    Optional[str]  = None
    website:  Optional[str]  = None


# ── Pomocné funkce ─────────────────────────────────────────────────────────────

def get_text(driver, selector: str, by=By.CSS_SELECTOR) -> Optional[str]:
    """Bezpečně vrátí text elementu, nebo None."""
    try:
        return driver.find_element(by, selector).text.strip() or None
    except NoSuchElementException:
        return None


def scroll_panel(driver, panel, times: int = 3):
    """Scrolluje výsledkový panel dolů, aby se načetly další firmy."""
    for _ in range(times):
        driver.execute_script("arguments[0].scrollTop += 800;", panel)
        time.sleep(SCROLL_PAUSE)


def build_driver() -> webdriver.Chrome:
    """Vytvoří headless Chrome driver."""
    options = Options()
    # Pro debug: zakomentuj headless a uvidíš, co se děje v prohlížeči
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=cs,en")
    options.add_argument("--window-size=1400,900")
    options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


# ── Hlavní scraper ─────────────────────────────────────────────────────────────

def scrape(query: str, max_results: int) -> list[Business]:
    print(f"\n🔍  Hledám: '{query}'  (max {max_results} výsledků)\n")
    driver = build_driver()
    wait   = WebDriverWait(driver, 10)
    results: list[Business] = []
    seen: set[str] = set()   # deduplikace podle jména + adresy

    try:
        url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
        driver.get(url)
        time.sleep(3)

        # ── Zavřeme cookie banner (pokud se objeví) ────────────────────────
        for selector in [
            'button[aria-label="Přijmout vše"]',
            'button[aria-label="Accept all"]',
            'form:last-child button',   # fallback — druhé tlačítko ve formuláři
        ]:
            try:
                btn = driver.find_element(By.CSS_SELECTOR, selector)
                btn.click()
                print("🍪  Cookie banner zavřen")
                time.sleep(2)
                break
            except NoSuchElementException:
                continue

        # ── Čekáme na výsledkový feed ──────────────────────────────────────
        # Google Maps používá různé kontejnery — zkusíme víc selektorů
        feed_selectors = [
            'div[role="feed"]',
            'div[aria-label*="Výsledky"]',
            'div[aria-label*="Results"]',
            'div.m6QErb[aria-label]',
        ]
        panel = None
        for sel in feed_selectors:
            try:
                panel = WebDriverWait(driver, 8).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                )
                print(f"✅  Výsledkový panel nalezen ({sel})\n")
                break
            except TimeoutException:
                continue

        if panel is None:
            # Poslední pokus — uložíme screenshot pro debug
            driver.save_screenshot("debug_screenshot.png")
            raise RuntimeError(
                "❌ Feed panel nenalezen. Screenshot uložen jako debug_screenshot.png\n"
                "   Zkus odstranit --headless=new a podívej se, co Google zobrazuje."
            )

        fast_wait    = WebDriverWait(driver, 5)
        processed    = 0
        no_new_scrolls = 0

        while len(results) < max_results:
            listings = driver.find_elements(By.CSS_SELECTOR, 'div[role="feed"] > div > div[jsaction]')

            if processed >= len(listings):
                scroll_panel(driver, panel, times=2)
                no_new_scrolls += 1
                new_listings = driver.find_elements(By.CSS_SELECTOR, 'div[role="feed"] > div > div[jsaction]')
                if len(new_listings) == len(listings) or no_new_scrolls >= 5:
                    end_marker = driver.find_elements(By.CSS_SELECTOR, "span.HlvSq")
                    print("\n⚠️   Konec výsledků na Mapách." if end_marker else "\n⚠️   Žádné nové výsledky po scrollu.")
                    break
                continue

            listing = listings[processed]
            processed += 1

            try:
                listing.click()

                try:
                    fast_wait.until(EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "h1.DUwDvf, h1.fontHeadlineLarge")
                    ))
                except TimeoutException:
                    time.sleep(CLICK_PAUSE)

                b = Business()
                import re

                # Název
                b.name = get_text(driver, "h1.DUwDvf") or \
                         get_text(driver, "h1.fontHeadlineLarge") or ""

                # Kategorie
                b.category = get_text(driver, "button.DkEaL")

                # Hodnocení
                star_el = None
                for r_sel in ["span.ZkP5Je", "span.MW4etd", "span.ceNzKf"]:
                    try:
                        star_el = driver.find_element(By.CSS_SELECTOR, r_sel)
                        break
                    except Exception:
                        continue
                if star_el:
                    lbl = star_el.get_attribute("aria-label") or ""
                    m_rating = re.search(r"[\d][.,][\d]", lbl)
                    b.rating = m_rating.group().replace(",", ".") if m_rating else (star_el.get_attribute("textContent") or "").strip() or None

                # Adresa
                b.address = get_text(driver, 'button[data-item-id="address"] .Io6YTe')

                # Telefon
                b.phone = get_text(driver, 'button[data-tooltip="Zkopírovat telefonní číslo"] .Io6YTe') or \
                          get_text(driver, 'button[data-item-id^="phone"] .Io6YTe')

                # Web
                b.website = get_text(driver, 'a[data-item-id^="authority"] .Io6YTe')

                key = f"{b.name}|{b.address}"
                if b.name and key not in seen:
                    seen.add(key)
                    results.append(b)
                    no_new_scrolls = 0
                    print(f"  [{len(results):>3}] {b.name[:50]:<50}  ⭐ {b.rating or '—'}  📞 {b.phone or '—'}")
                elif key in seen:
                    print(f"  [dup] přeskočeno: {b.name[:50]}")

            except Exception:
                continue

    finally:
        driver.quit()

    return results


# ── Export ─────────────────────────────────────────────────────────────────────

def save_csv(data: list[Business], path: str):
    col_names = [f.name for f in fields(Business)]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=col_names)
        writer.writeheader()
        writer.writerows([asdict(b) for b in data])
    print(f"\n💾  CSV  → {path}")


def save_json(data: list[Business], path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([asdict(b) for b in data], f, ensure_ascii=False, indent=2)
    print(f"💾  JSON → {path}")


def print_table(data: list[Business]):
    if not data:
        return
    df = pd.DataFrame([asdict(b) for b in data])
    df.index += 1
    pd.set_option("display.max_colwidth", 30)
    pd.set_option("display.width", 120)
    print("\n" + "─" * 120)
    print(df[["name", "category", "rating", "address", "phone", "website"]].to_string())
    print("─" * 120)


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    businesses = scrape(SEARCH_QUERY, MAX_RESULTS)

    if businesses:
        print_table(businesses)
        save_csv(businesses, OUTPUT_CSV)
        save_json(businesses, OUTPUT_JSON)
        print(f"\n✅  Hotovo! Staženo {len(businesses)} firem.\n")
    else:
        print("\n❌  Žádné výsledky nenalezeny.\n")
