# pipeline.py
"""
Capstone: Data Pipeline
───────────────────────
28. Domain: Weather + News Aggregation
29. Pipeline: Ingestion → Storage → Processing
30. Sources: CSV File + Weather API + News RSS Scraping
31. Storage: SQLite
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import sqlite3
import time
import os
import random
from datetime import datetime

DB_NAME = "platform.db"
CSV_FILE = "sample_cities.csv"
WEATHER_API_KEY = "YOUR_API_KEY"  # Get free key from openweathermap.org
WEATHER_API_URL = "https://api.openweathermap.org/data/2.5/weather"
USER_AGENT = "StudentCapstoneProject/1.0"


# ══════════════════════════════════════════════════════════════════════════
# DATABASE SETUP (Question 31)
# ══════════════════════════════════════════════════════════════════════════

def init_database():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT UNIQUE NOT NULL,
            country TEXT,
            latitude REAL,
            longitude REAL,
            population INTEGER,
            added_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT,
            country TEXT,
            temperature REAL,
            feels_like REAL,
            humidity INTEGER,
            pressure INTEGER,
            wind_speed REAL,
            description TEXT,
            icon TEXT,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            headline TEXT,
            author TEXT,
            published_date TEXT,
            category TEXT,
            summary TEXT,
            source TEXT,
            url TEXT UNIQUE,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            action TEXT,
            records_count INTEGER,
            status TEXT,
            message TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized")


def log_pipeline(source, action, count, status, message=""):
    conn = sqlite3.connect(DB_NAME)
    conn.execute(
        "INSERT INTO pipeline_logs (source, action, records_count, status, message) VALUES (?,?,?,?,?)",
        (source, action, count, status, message)
    )
    conn.commit()
    conn.close()


# ══════════════════════════════════════════════════════════════════════════
# SOURCE 1: CSV FILE (Question 30 - File Source)
# ══════════════════════════════════════════════════════════════════════════

def ingest_csv():
    print("\n📁 [SOURCE 1] Ingesting CSV...")

    if not os.path.exists(CSV_FILE):
        print(f"  ❌ {CSV_FILE} not found!")
        return

    df = pd.read_csv(CSV_FILE)
    df['city'] = df['city'].str.strip()
    df['country'] = df['country'].str.strip()
    df = df.dropna(subset=['city']).drop_duplicates(subset=['city'])

    conn = sqlite3.connect(DB_NAME)
    inserted = 0
    for _, row in df.iterrows():
        try:
            conn.execute(
                "INSERT OR IGNORE INTO cities (city, country, latitude, longitude, population) VALUES (?,?,?,?,?)",
                (row['city'], row['country'], row['latitude'], row['longitude'], int(row['population']))
            )
            inserted += 1
        except Exception as e:
            print(f"  ⚠️ {row['city']}: {e}")

    conn.commit()
    conn.close()
    print(f"  ✅ Loaded {inserted} cities")
    log_pipeline("CSV", "ingest", inserted, "SUCCESS")


# ══════════════════════════════════════════════════════════════════════════
# SOURCE 2: WEATHER API (Question 30 - API Source)
# ══════════════════════════════════════════════════════════════════════════

def fetch_weather():
    print("\n🌤️  [SOURCE 2] Fetching Weather...")

    conn = sqlite3.connect(DB_NAME)
    cities = conn.execute("SELECT city, country FROM cities").fetchall()
    conn.close()

    if not cities:
        print("  ⚠️ No cities. Run CSV ingestion first.")
        return

    weather_data = []

    for city, country in cities:
        try:
            if WEATHER_API_KEY != "YOUR_API_KEY":
                # Real API call
                params = {"q": f"{city},{country}", "appid": WEATHER_API_KEY, "units": "metric"}
                resp = requests.get(WEATHER_API_URL, params=params, timeout=10)
                resp.raise_for_status()
                d = resp.json()
                weather_data.append({
                    "city": city, "country": country,
                    "temperature": d['main']['temp'],
                    "feels_like": d['main']['feels_like'],
                    "humidity": d['main']['humidity'],
                    "pressure": d['main']['pressure'],
                    "wind_speed": d['wind']['speed'],
                    "description": d['weather'][0]['description'],
                    "icon": d['weather'][0]['icon'],
                })
            else:
                # Demo data (no API key needed)
                weather_data.append({
                    "city": city, "country": country,
                    "temperature": round(random.uniform(8, 42), 1),
                    "feels_like": round(random.uniform(8, 44), 1),
                    "humidity": random.randint(25, 95),
                    "pressure": random.randint(1000, 1025),
                    "wind_speed": round(random.uniform(1, 20), 1),
                    "description": random.choice(["clear sky", "few clouds", "rain", "sunny", "overcast", "thunderstorm"]),
                    "icon": "01d",
                })

            print(f"  ✅ {city}: {weather_data[-1]['temperature']}°C, {weather_data[-1]['description']}")
            time.sleep(0.5)

        except Exception as e:
            print(f"  ❌ {city}: {e}")

    conn = sqlite3.connect(DB_NAME)
    for w in weather_data:
        conn.execute(
            "INSERT INTO weather (city,country,temperature,feels_like,humidity,pressure,wind_speed,description,icon) VALUES (?,?,?,?,?,?,?,?,?)",
            (w['city'], w['country'], w['temperature'], w['feels_like'],
             w['humidity'], w['pressure'], w['wind_speed'], w['description'], w['icon'])
        )
    conn.commit()
    conn.close()

    print(f"  💾 Saved weather for {len(weather_data)} cities")
    log_pipeline("Weather API", "fetch", len(weather_data), "SUCCESS")


# ══════════════════════════════════════════════════════════════════════════
# SOURCE 3: NEWS RSS SCRAPING (Question 30 - Web Scraping)
# ══════════════════════════════════════════════════════════════════════════

def scrape_news():
    print("\n📰 [SOURCE 3] Scraping News RSS...")

    feeds = [
        ("https://feeds.bbci.co.uk/news/world/rss.xml",                    "BBC News",    "World"),
        ("https://feeds.bbci.co.uk/news/technology/rss.xml",               "BBC News",    "Technology"),
        ("https://feeds.bbci.co.uk/news/business/rss.xml",                 "BBC News",    "Business"),
        ("https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",  "BBC News",    "Science"),
        ("https://www.aljazeera.com/xml/rss/all.xml",                      "Al Jazeera",  "World"),
        ("https://rss.nytimes.com/services/xml/rss/nyt/World.xml",         "NY Times",    "World"),
    ]

    headers = {"User-Agent": USER_AGENT}
    all_articles = []

    for feed_url, source, category in feeds:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.content, "xml")

            items = soup.find_all("item")[:5]
            for item in items:
                title = item.find("title").text.strip() if item.find("title") else ""
                link = item.find("link").text.strip() if item.find("link") else ""
                pub_date = item.find("pubDate").text.strip() if item.find("pubDate") else ""
                author_tag = item.find("dc:creator") or item.find("author")
                author = author_tag.text.strip() if author_tag else source
                desc = item.find("description")
                summary = BeautifulSoup(desc.text, "html.parser").get_text(strip=True) if desc else ""

                if title and link:
                    all_articles.append({
                        "headline": title, "author": author,
                        "published_date": pub_date, "category": category,
                        "summary": summary[:500], "source": source, "url": link,
                    })

            print(f"  ✅ {source} ({category}): {len(items)} articles")
            time.sleep(1)

        except Exception as e:
            print(f"  ❌ {source} ({category}): {e}")

    conn = sqlite3.connect(DB_NAME)
    saved = 0
    for a in all_articles:
        try:
            conn.execute(
                "INSERT OR IGNORE INTO news (headline,author,published_date,category,summary,source,url) VALUES (?,?,?,?,?,?,?)",
                (a['headline'], a['author'], a['published_date'], a['category'], a['summary'], a['source'], a['url'])
            )
            saved += 1
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()

    print(f"  💾 Saved {saved} articles")
    log_pipeline("News RSS", "scrape", saved, "SUCCESS")


# ══════════════════════════════════════════════════════════════════════════
# DATA PROCESSING (Question 29 - Processing Layer)
# ══════════════════════════════════════════════════════════════════════════

def process_data():
    print("\n⚙️  Processing Data...")
    conn = sqlite3.connect(DB_NAME)

    weather_df = pd.read_sql("SELECT * FROM weather", conn)
    news_df = pd.read_sql("SELECT * FROM news", conn)

    if not weather_df.empty:
        hottest = weather_df.loc[weather_df['temperature'].idxmax()]
        coldest = weather_df.loc[weather_df['temperature'].idxmin()]
        print(f"  🔥 Hottest: {hottest['city']} ({hottest['temperature']}°C)")
        print(f"  🥶 Coldest: {coldest['city']} ({coldest['temperature']}°C)")
        print(f"  🌡️  Average: {weather_df['temperature'].mean():.1f}°C")

    if not news_df.empty:
        print(f"  📰 Total news: {len(news_df)}")
        print(f"  📰 Sources: {news_df['source'].nunique()}")

    conn.close()
    log_pipeline("Processing", "clean", 0, "SUCCESS")


# ══════════════════════════════════════════════════════════════════════════
# RUN FULL PIPELINE
# ══════════════════════════════════════════════════════════════════════════

def run_full_pipeline():
    print("=" * 55)
    print("  🚀 INTEGRATED DATA ENGINEERING PLATFORM")
    print("=" * 55)

    start = time.time()

    init_database()
    ingest_csv()
    fetch_weather()
    scrape_news()
    process_data()

    elapsed = time.time() - start
    print(f"\n{'=' * 55}")
    print(f"  ✅ Pipeline done in {elapsed:.1f}s")
    print(f"  💾 Data stored in: {DB_NAME}")
    print(f"  🌐 Now run: uvicorn app:app --reload")
    print(f"{'=' * 55}")


if __name__ == "__main__":
    run_full_pipeline()