"""Scraping (Selenium uniquement) et nettoyage des deux sources.
Les sélecteurs et le nettoyage sont ceux du notebook."""
import os
import re
import shutil
import sys

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

DAKAR_URL = "https://dakar-auto.com/senegal/voitures-4?&page={}"
GAARAAS_URL = "https://www.gaaraas.com/fr/users/dakar-auto?page={}"
DAKAR_CONTAINER = "div.listings-cards__list-item"
GAARAAS_CONTAINER = "a[href*='/vehicle_listings/annonce-']"

DAKAR_COLUMNS = ['brand', 'model', 'year', 'condition', 'price', 'mileage',
                 'transmission', 'fuel', 'owner', 'img_link', 'category']
GAARAAS_COLUMNS = ['brand', 'model', 'year', 'price', 'mileage', 'gearbox', 'region']
TWO_WORDS_BRANDS = ['Land Rover', 'Range Rover', 'Alfa Romeo', 'Aston Martin']


# ------------------------------------------------------------------
# Navigateur
# ------------------------------------------------------------------
def find_browser():
    """Cherche Chromium et son pilote (serveur Linux, installés par packages.txt)."""
    chromium = shutil.which("chromium") or shutil.which("chromium-browser")
    chromedriver = shutil.which("chromedriver")
    if not chromedriver:
        for path in ["/usr/lib/chromium/chromedriver", "/usr/lib/chromium-browser/chromedriver"]:
            if os.path.exists(path):
                chromedriver = path
    return chromium, chromedriver


def browser_status():
    """Informations affichées dans la page Scraper pour comprendre un problème de navigateur."""
    chromium, chromedriver = find_browser()
    return {"systeme": sys.platform, "chromium": chromium, "chromedriver": chromedriver,
            "google_chrome": shutil.which("google-chrome")}


def get_driver():
    """Chrome sans fenêtre (nécessaire sur un serveur comme Streamlit Cloud)."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")   # grande fenêtre : tous les éléments restent visibles
    chromium, chromedriver = find_browser()
    if chromium and chromedriver:                      # serveur Linux (packages.txt)
        options.binary_location = chromium
        return webdriver.Chrome(service=Service(chromedriver), options=options)
    if sys.platform.startswith("linux") and not shutil.which("google-chrome"):
        raise RuntimeError(
            f"Chromium est introuvable sur ce serveur (chromium : {chromium}, chromedriver : {chromedriver}). "
            "Vérifie que le fichier packages.txt est à la racine du dépôt GitHub avec les lignes "
            "'chromium' et 'chromium-driver', puis redémarre ou redéploie l'application.")
    return webdriver.Chrome(options=options)           # ordinateur local avec Chrome


def get_containers(driver, css, timeout=8):
    """Attend les annonces de la page ; liste vide si la page n'en a pas."""
    try:
        WebDriverWait(driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, css)))
    except Exception:
        return []
    return driver.find_elements(By.CSS_SELECTOR, css)


# ------------------------------------------------------------------
# Scraping
# ------------------------------------------------------------------
def scrape_dakar_auto(nb_pages, on_progress=None):
    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, nb_pages + 1):
            driver.get(DAKAR_URL.format(index_page))
            containers = get_containers(driver, DAKAR_CONTAINER)
            if not containers:          # plus d'annonces : on s'arrête
                break
            data = []
            for container in containers:
                try:
                    title = container.find_element(By.CSS_SELECTOR, 'h2.listing-card__header__title a').text.strip()
                    price = container.find_element(By.CSS_SELECTOR, 'h3.listing-card__header__price').text.strip()
                    cat_cond = container.find_element(By.CSS_SELECTOR, 'h4.listing-card__header__category').text
                    condition = container.find_element(By.CSS_SELECTOR, 'h4.listing-card__header__category small').text.strip()
                    owner = container.find_element(By.CSS_SELECTOR, 'p.time-author a').text.strip()
                    img_link = container.find_element(By.CSS_SELECTOR, 'div.listing-card__aside img').get_attribute('src')
                    attributes = "|".join([li.text.strip() for li in container.find_elements(
                        By.CSS_SELECTOR, 'ul.listing-card__attribute-list li.listing-card__attribute')])
                    data.append({'title': title, 'price': price, 'cat_cond': cat_cond, 'condition': condition,
                                 'attributes': attributes, 'owner': owner, 'img_link': img_link})
                except Exception:
                    pass
            df = pd.concat([df, pd.DataFrame(data)], axis=0).reset_index(drop=True)
            if on_progress:
                on_progress(index_page, nb_pages, len(df))
    finally:
        driver.quit()
    return df


def scrape_gaaraas(nb_pages, on_progress=None):
    driver = get_driver()
    df = pd.DataFrame()
    try:
        for index_page in range(1, nb_pages + 1):
            driver.get(GAARAAS_URL.format(index_page))
            containers = get_containers(driver, GAARAAS_CONTAINER)
            if not containers:
                break
            data = []
            for container in containers:
                try:
                    title_el = container.find_element(By.CSS_SELECTOR, '.ad-specification .specification-section h4')
                    title = (title_el.get_attribute('title') or title_el.text).strip()
                    region = container.find_element(By.CSS_SELECTOR, '.ad-specification .location').text.strip()
                    price = container.find_element(By.CSS_SELECTOR, '.ad-vehicle-price .price').text.strip()
                    mileage_el = container.find_elements(By.CSS_SELECTOR, '.ad-vehicle-mileage .value')
                    mileage = mileage_el[0].text.strip() if mileage_el else None
                    gearbox_el = container.find_elements(By.CSS_SELECTOR, '.ad-vehicle-engine .transmission span')
                    gearbox = gearbox_el[0].text.strip() if gearbox_el else None
                    link = container.get_attribute('href')
                    data.append({'title': title, 'price': price, 'mileage': mileage,
                                 'gearbox': gearbox, 'region': region, 'link': link})
                except Exception:
                    pass
            df = pd.concat([df, pd.DataFrame(data)], axis=0).reset_index(drop=True)
            if on_progress:
                on_progress(index_page, nb_pages, len(df))
    finally:
        driver.quit()
    return df


# ------------------------------------------------------------------
# Nettoyage
# ------------------------------------------------------------------
def get_brand(text):
    t = text.strip()
    for b in TWO_WORDS_BRANDS:
        if t.lower().startswith(b.lower()):
            return b
    return t.split()[0] if t else None


def fill_missing(df, has_condition):
    """Valeurs manquantes : année et kilométrage = médiane (0 km pour un véhicule neuf).
    Le prix manquant reste vide (on ne l'invente pas). Les colonnes numériques deviennent des entiers."""
    df = df.copy()
    for col in ['year', 'price', 'mileage']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df['year'] = df['year'].fillna(df['year'].median())
    if has_condition:
        is_new = df['condition'].fillna('').str.lower().str.startswith('neu')
        df.loc[is_new & df['mileage'].isna(), 'mileage'] = 0
    df['mileage'] = df['mileage'].fillna(df['mileage'].median())
    for col in ['year', 'price', 'mileage']:
        df[col] = df[col].round().astype('Int64')
    return df


def clean_dakar(df_raw):
    df = df_raw.copy().drop_duplicates().reset_index(drop=True)
    if df.empty:
        return pd.DataFrame(columns=DAKAR_COLUMNS)

    df['brand'] = df['title'].apply(get_brand)
    df['year'] = pd.to_numeric(df['title'].str.split().str[-1], errors='coerce')
    df['year'] = df['year'].where(df['year'].between(1950, 2027))   # années impossibles -> vide
    df['model'] = df.apply(lambda r: r['title'].strip()[len(r['brand']):].rsplit(' ', 1)[0].strip(), axis=1)

    df['cat_cond'] = df['cat_cond'].str.split().str.join(' ')
    df['category'] = df.apply(lambda r: r['cat_cond'].replace(r['condition'], '', 1).strip(), axis=1)

    df['price'] = pd.to_numeric(df['price'].str.replace(r'\D', '', regex=True), errors='coerce')

    def get_mileage(attr):
        for a in attr.split('|'):
            if 'km' in a.lower():
                return pd.to_numeric(re.sub(r'\D', '', a), errors='coerce')
        return None

    def get_transmission(attr):
        for a in attr.split('|'):
            if a.strip() in ['Automatique', 'Manuelle']:
                return a.strip()
        return None

    def get_fuel(attr):
        for a in attr.split('|'):
            if a.strip() in ['Essence', 'Diesel', 'Électrique', 'Electrique', 'Hybrides', 'Hybrides rechargeables']:
                return a.strip()
        return None

    df['mileage'] = df['attributes'].apply(get_mileage)
    df['transmission'] = df['attributes'].apply(get_transmission)
    df['fuel'] = df['attributes'].apply(get_fuel)
    df['owner'] = df['owner'].str.replace('Par ', '', n=1, regex=False).str.strip()
    return fill_missing(df[DAKAR_COLUMNS], has_condition=True)


def clean_gaaraas(df_raw):
    df = df_raw.copy().drop_duplicates().reset_index(drop=True)
    if df.empty:
        return pd.DataFrame(columns=GAARAAS_COLUMNS)

    df['year'] = pd.to_numeric(df['title'].str.split().str[0], errors='coerce')
    df['year'] = df['year'].where(df['year'].between(1950, 2027))   # années impossibles -> vide
    rest = df['title'].str.split(n=1).str[1].fillna('')
    df['brand'] = rest.apply(get_brand)
    df['model'] = [r.strip()[len(b):].strip() if b else '' for r, b in zip(rest, df['brand'])]

    df['price'] = pd.to_numeric(df['price'].fillna('').astype(str).str.replace(r'\D', '', regex=True), errors='coerce')
    df['mileage'] = pd.to_numeric(df['mileage'].fillna('').astype(str).str.replace(r'\D', '', regex=True), errors='coerce')
    df['gearbox'] = df['gearbox'].str.strip()
    df['region'] = df['region'].str.split().str.join(' ')
    return fill_missing(df[GAARAAS_COLUMNS], has_condition=False)
