import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os
import textwrap
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
from collections import Counter

USER_AGENT = "StudentDataEngineeringApp/1.0 (student@example.com)"
CSV_FILENAME = "scraped_news.csv"

# ── robots.txt Compliance ──────────────────────────────────────────────────
def can_fetch_url(url, user_agent=USER_AGENT):
    """18. Ensure compliance with robots.txt."""
    try:
        parsed_url = urlparse(url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
        robots_url = f"{base_url}/robots.txt"

        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()

        is_allowed = rp.can_fetch(user_agent, url)
        if not is_allowed:
            print(f"🚫 robots.txt forbids scraping: {url}")
        return is_allowed
    except Exception:
        return True

# ── Single Article Scraper ─────────────────────────────────────────────────
def scrape_news_article(url, category="General"):
    """17 & 19. Scrape articles and extract specific fields ethically."""
    if not can_fetch_url(url):
        return None

    headers = {"User-Agent": USER_AGENT}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')

        headline_tag = soup.find('h1')
        headline = headline_tag.get_text(strip=True) if headline_tag else "Unknown Headline"

        author_tag = soup.find(attrs={"name": "author"}) or soup.find(rel="author")
        author = author_tag['content'] if author_tag and author_tag.has_attr('content') else "Unknown Author"

        date_tag = soup.find('time') or soup.find(attrs={"property": "article:published_time"})
        pub_date = date_tag.get('datetime', date_tag.get('content', "Unknown Date")) if date_tag else "Unknown Date"

        article_body = soup.find('article')
        paragraphs = article_body.find_all('p') if article_body else soup.find_all('p')
        content = " ".join([p.get_text(strip=True) for p in paragraphs])

        return {
            "Headline": headline,
            "Author": author,
            "Publication_Date": pub_date,
            "Category": category,
            "Content": content,
            "Content_Length": len(content),
            "Source": urlparse(url).netloc,
            "URL": url
        }
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Failed to scrape {url}: {e}")
        return None

# ── NEW: RSS Feed Scraper ──────────────────────────────────────────────────
def scrape_rss_feed(feed_url, source_name, category="General", limit=10):
    """17. Scrape news from RSS feeds (ethical - feeds are meant to be read)."""
    headers = {"User-Agent": USER_AGENT}
    articles = []

    try:
        response = requests.get(feed_url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "xml")

        items = soup.find_all("item")[:limit]

        for item in items:
            title = item.find("title").text.strip() if item.find("title") else "No Title"
            link = item.find("link").text.strip() if item.find("link") else ""
            pub_date = item.find("pubDate").text.strip() if item.find("pubDate") else "Unknown Date"
            author = item.find("dc:creator") or item.find("author")
            author = author.text.strip() if author else source_name
            desc = item.find("description")
            summary = BeautifulSoup(desc.text, "html.parser").get_text(strip=True) if desc else ""

            articles.append({
                "Headline": title,
                "Author": author,
                "Publication_Date": pub_date,
                "Category": category,
                "Content": summary,
                "Content_Length": len(summary),
                "Source": source_name,
                "URL": link
            })

        print(f"  ✅ {source_name} ({category}): {len(articles)} articles")
    except Exception as e:
        print(f"  ❌ {source_name} failed: {e}")

    return articles

# ── NEW: Hacker News API Scraper ───────────────────────────────────────────
def scrape_hacker_news(limit=10):
    """17. Scrape Hacker News using their official public API."""
    articles = []
    try:
        response = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10
        )
        story_ids = response.json()[:limit]

        for sid in story_ids:
            story = requests.get(
                f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=10
            ).json()

            if story and story.get("type") == "story":
                articles.append({
                    "Headline": story.get("title", "No Title"),
                    "Author": story.get("by", "Unknown"),
                    "Publication_Date": time.strftime(
                        "%Y-%m-%d %H:%M", time.localtime(story.get("time", 0))
                    ),
                    "Category": "Technology",
                    "Content": f"Score: {story.get('score',0)} | "
                               f"Comments: {story.get('descendants',0)}",
                    "Content_Length": 0,
                    "Source": "Hacker News",
                    "URL": story.get("url", f"https://news.ycombinator.com/item?id={sid}")
                })
            time.sleep(0.3)

        print(f"  ✅ Hacker News: {len(articles)} articles")
    except Exception as e:
        print(f"  ❌ Hacker News failed: {e}")

    return articles

# ── Main Scraper ───────────────────────────────────────────────────────────
def run_scraper():
    """Scrapes from MULTIPLE sources and saves to CSV."""
    all_articles = []

    print("\n🕷️  Starting Multi-Source Scraper...")
    print("-" * 45)

    # ── Source 1: Python Blog (direct HTML scrape) ─────────────────────
    print("\n📡 Source: Python Blog")
    direct_urls = [
        {"url": "https://blog.python.org/2023/10/python-3120-is-now-available.html", "category": "Technology"},
        {"url": "https://blog.python.org/2023/12/python-3121-is-now-available.html", "category": "Technology"},
    ]
    for item in direct_urls:
        print(f"  Scraping: {item['url'][:60]}...")
        article = scrape_news_article(item["url"], item["category"])
        if article:
            all_articles.append(article)
        time.sleep(2)

    # ── Source 2: BBC News RSS Feeds ───────────────────────────────────
    print("\n📡 Source: BBC News RSS")
    bbc_feeds = [
        ("https://feeds.bbci.co.uk/news/technology/rss.xml", "Technology"),
        ("https://feeds.bbci.co.uk/news/world/rss.xml",      "World"),
        ("https://feeds.bbci.co.uk/news/business/rss.xml",   "Business"),
        ("https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "Science"),
    ]
    for feed_url, category in bbc_feeds:
        articles = scrape_rss_feed(feed_url, "BBC News", category, limit=5)
        all_articles.extend(articles)
        time.sleep(1)

    # ── Source 3: Al Jazeera RSS ───────────────────────────────────────
    print("\n📡 Source: Al Jazeera RSS")
    al_feeds = [
        ("https://www.aljazeera.com/xml/rss/all.xml", "World News"),
    ]
    for feed_url, category in al_feeds:
        articles = scrape_rss_feed(feed_url, "Al Jazeera", category, limit=5)
        all_articles.extend(articles)
        time.sleep(1)

    # ── Source 4: Google News RSS ──────────────────────────────────────
    print("\n📡 Source: Google News RSS")
    google_feeds = [
        ("https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRGRqTVhZU0FtVnVHZ0pWVXlnQVAB?hl=en-US", "Technology"),
        ("https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx6TVdZU0FtVnVHZ0pWVXlnQVAB?hl=en-US", "Business"),
        ("https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRFp0Y1RjU0FtVnVHZ0pWVXlnQVAB?hl=en-US", "Science"),
    ]
    for feed_url, category in google_feeds:
        articles = scrape_rss_feed(feed_url, "Google News", category, limit=5)
        all_articles.extend(articles)
        time.sleep(1)

    # ── Source 5: Hacker News API ──────────────────────────────────────
    print("\n📡 Source: Hacker News API")
    hn_articles = scrape_hacker_news(limit=10)
    all_articles.extend(hn_articles)

    # ── Save Everything ────────────────────────────────────────────────
    print("\n" + "-" * 45)
    if all_articles:
        df = pd.DataFrame(all_articles)
        df.to_csv(CSV_FILENAME, index=False)
        print(f"✅ Saved {len(df)} articles from {df['Source'].nunique()} sources to {CSV_FILENAME}")
        print(f"\n📊 Breakdown:")
        print(df['Source'].value_counts().to_string())
    else:
        print("❌ No data was scraped.")

# ── View Headlines ─────────────────────────────────────────────────────────
def view_headlines():
    if not os.path.exists(CSV_FILENAME):
        print("\n⚠️ No data found. Run scraper first (Option 1).")
        return

    df = pd.read_csv(CSV_FILENAME)

    # Let user filter by source
    sources = df['Source'].unique()
    print("\n--- Filter by Source ---")
    print("0. All Sources")
    for i, src in enumerate(sources, 1):
        print(f"{i}. {src}")

    try:
        choice = int(input("\nPick a source (0 for all): "))
        if 1 <= choice <= len(sources):
            df = df[df['Source'] == sources[choice - 1]]
    except ValueError:
        pass

    print(f"\n--- Headlines ({len(df)} articles) ---")
    for i, row in df.iterrows():
        print(f"[{i + 1}] [{row['Source']:<15}] {row['Headline'][:70]}")

# ── Read Article ───────────────────────────────────────────────────────────
def read_article():
    if not os.path.exists(CSV_FILENAME):
        print("\n⚠️ No data found. Run scraper first (Option 1).")
        return

    df = pd.read_csv(CSV_FILENAME)
    view_headlines()

    try:
        choice = int(input("\nEnter article number (0 to cancel): "))
        if choice == 0:
            return
        if 1 <= choice <= len(df):
            a = df.iloc[choice - 1]
            print("\n" + "=" * 60)
            print(f"🗞️  {a['Headline'].upper()}")
            print(f"👤 {a['Author']} | 📅 {a['Publication_Date']} | 🏷️ {a['Category']}")
            print(f"📰 Source: {a['Source']}")
            print("=" * 60)
            print(f"\n{textwrap.fill(str(a['Content']), width=80)}\n")
            print(f"🔗 {a['URL']}")
            print("=" * 60)
        else:
            print("Invalid selection.")
    except ValueError:
        print("Enter a valid number.")

# ── Enhanced Analysis ──────────────────────────────────────────────────────
def analyze_data():
    """21. Analyze trends and patterns in collected news data."""
    if not os.path.exists(CSV_FILENAME):
        print("\n⚠️ No data found. Run scraper first (Option 1).")
        return

    df = pd.read_csv(CSV_FILENAME)

    print("\n" + "=" * 50)
    print("       📊 NEWS DATA ANALYSIS")
    print("=" * 50)

    # Basic stats
    print(f"\n📌 Total Articles: {len(df)}")
    print(f"📌 Sources:        {df['Source'].nunique()}")
    print(f"📌 Categories:     {df['Category'].nunique()}")

    # Articles per source
    print("\n📰 Articles by Source:")
    for src, count in df['Source'].value_counts().items():
        bar = "█" * count
        print(f"  {src:<20} {bar} {count}")

    # Articles per category
    print("\n🏷️  Articles by Category:")
    for cat, count in df['Category'].value_counts().items():
        bar = "█" * count
        print(f"  {cat:<20} {bar} {count}")

    # Avg content length by source
    print("\n📏 Avg Content Length (chars) by Source:")
    avg_len = df.groupby('Source')['Content_Length'].mean().round(0)
    for src, length in avg_len.items():
        print(f"  {src:<20} {int(length):,} chars")

    # Top keywords in headlines
    print("\n🔑 Top 10 Keywords in Headlines:")
    stop_words = {
        "the", "a", "an", "in", "of", "and", "to", "is", "for", "on",
        "with", "at", "by", "as", "it", "its", "from", "has", "was",
        "are", "be", "this", "that", "will", "not", "or", "but", "how",
        "new", "after", "over", "says", "said", "-", "—", "|", "been"
    }
    all_words = " ".join(df['Headline'].dropna()).lower().split()
    filtered = [w for w in all_words if w not in stop_words and len(w) > 2]

    for word, count in Counter(filtered).most_common(10):
        bar = "█" * count
        print(f"  {word:<20} {bar} {count}")

    # Source vs Category cross table
    print("\n📋 Source × Category Matrix:")
    cross = pd.crosstab(df['Source'], df['Category'])
    print(cross.to_string())

    print("\n" + "=" * 50)

# ── Main Menu ──────────────────────────────────────────────────────────────
def main_menu():
    while True:
        print("\n" + "=" * 40)
        print("     📰 INTERACTIVE NEWS TERMINAL")
        print("=" * 40)
        print("1. 🕷️  Scrape News (Multiple Sources)")
        print("2. 📋 View Headlines")
        print("3. 📖 Read an Article")
        print("4. 📊 View Data Analysis")
        print("5. 🚪 Exit")
        print("=" * 40)

        choice = input("Enter your choice (1-5): ")

        if   choice == '1': run_scraper()
        elif choice == '2': view_headlines()
        elif choice == '3': read_article()
        elif choice == '4': analyze_data()
        elif choice == '5':
            print("Goodbye! 👋")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main_menu()