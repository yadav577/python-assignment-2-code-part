import requests
from bs4 import BeautifulSoup
import pandas as pd
from collections import Counter
import time

# ── 1. Check robots.txt (Ethical Practice) ────────────────────────────────
def check_robots(url):
    print(f"Always check robots.txt before scraping: {url}/robots.txt")
    print("Tip: Never scrape sites that disallow it in robots.txt")

# ── 2. Scrape News from BBC RSS Feed ──────────────────────────────────────
def scrape_news():
    url = "https://feeds.bbci.co.uk/news/technology/rss.xml"
    
    headers = {"User-Agent": "Mozilla/5.0 (Educational Project)"}
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, "xml")
    
    articles = []
    
    for item in soup.find_all("item"):
        article = {
            "title":    item.find("title").text        if item.find("title")       else "N/A",
            "link":     item.find("link").text         if item.find("link")        else "N/A",
            "author":   item.find("author").text       if item.find("author")      else "BBC News",
            "date":     item.find("pubDate").text      if item.find("pubDate")     else "N/A",
            "category": item.find("category").text     if item.find("category")    else "Technology",
            "summary":  item.find("description").text  if item.find("description") else "N/A",
        }
        articles.append(article)
        time.sleep(0.5)  # Be polite - don't overload server
    
    return articles

# ── 3. Store Data ──────────────────────────────────────────────────────────
def store_data(articles):
    df = pd.DataFrame(articles)
    df.to_csv("news_data.csv", index=False)
    print(df.head())
    print(f"\nSaved {len(df)} articles to news_data.csv")
    return df

# ── 4. Analyze Data ────────────────────────────────────────────────────────
def analyze_data(df):
    print("\n===== NEWS ANALYSIS =====")
    
    # Count articles per category
    print("\nArticles by Category:")
    print(df["category"].value_counts())
    
    # Most common words in titles
    all_words = " ".join(df["title"]).lower().split()
    stop_words = {"the", "a", "in", "of", "and", "to", "is", "for"}
    filtered  = [w for w in all_words if w not in stop_words]
    
    print("\nTop 5 Keywords in Headlines:")
    for word, count in Counter(filtered).most_common(5):
        print(f"  {word}: {count}")

# ── Main ───────────────────────────────────────────────────────────────────
check_robots("https://www.bbc.com")
articles = scrape_news()
df       = store_data(articles)
analyze_data(df)