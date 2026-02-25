# app.py
"""
Capstone: FastAPI Server
────────────────────────
29. API Layer + Visualization Layer
32. Expose processed data through REST API
"""

import json
import sqlite3
from typing import Optional
from collections import Counter
from datetime import datetime

from fastapi import FastAPI, Query, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

# ══════════════════════════════════════════════════════════════════════════
# APP SETUP
# ══════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title="DataFlow Platform",
    description="Capstone Project — Weather & News Aggregation API",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS (allows frontend to call API) ─────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Templates ──────────────────────────────────────────────────────────
templates = Jinja2Templates(directory="templates")
templates.env.filters["tojson"] = lambda x: json.dumps(x)

DB_NAME = "platform.db"


# ══════════════════════════════════════════════════════════════════════════
# DATABASE HELPER
# ══════════════════════════════════════════════════════════════════════════

def get_db():
    """Get database connection with Row factory."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def query_db(sql: str, params: tuple = (), one: bool = False):
    """Run a query and return results as list of dicts."""
    conn = get_db()
    try:
        rows = conn.execute(sql, params).fetchall()
        result = [dict(row) for row in rows]
        return result[0] if one and result else result
    finally:
        conn.close()


# ══════════════════════════════════════════════════════════════════════════
# STARTUP EVENT
# ══════════════════════════════════════════════════════════════════════════

@app.on_event("startup")
def startup_info():
    """Show helpful info when server starts."""
    print("\n" + "=" * 55)
    print("  🌐 DataFlow Platform — FastAPI Server")
    print("=" * 55)
    print("  Dashboard  → http://127.0.0.1:8000")
    print("  Swagger UI → http://127.0.0.1:8000/docs")
    print("  ReDoc      → http://127.0.0.1:8000/redoc")
    print("  Stats API  → http://127.0.0.1:8000/api/stats")
    print("=" * 55 + "\n")


# ══════════════════════════════════════════════════════════════════════════
# CITIES ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@app.get("/api/cities", tags=["🏙️ Cities"])
def get_cities():
    """Returns all cities from CSV ingestion."""
    cities = query_db("SELECT * FROM cities ORDER BY city")
    return {
        "status": "success",
        "count": len(cities),
        "data": cities,
    }


@app.get("/api/cities/{city_name}", tags=["🏙️ Cities"])
def get_city(city_name: str):
    """Returns single city details."""
    city = query_db("SELECT * FROM cities WHERE city = ?", (city_name,), one=True)

    if not city:
        raise HTTPException(status_code=404, detail=f"City '{city_name}' not found")
    return {"status": "success", "data": city}


# ══════════════════════════════════════════════════════════════════════════
# WEATHER ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@app.get("/api/weather", tags=["🌤️ Weather"])
def get_weather(
    city: Optional[str] = Query(None, description="Filter by city name"),
):
    """
    Returns weather data.
    - No params → latest weather for all cities
    - ?city=Delhi → weather for specific city
    """
    if city:
        rows = query_db(
            "SELECT * FROM weather WHERE city = ? ORDER BY fetched_at DESC LIMIT 1",
            (city,),
        )
        if not rows:
            raise HTTPException(status_code=404, detail=f"No weather data for '{city}'")
    else:
        rows = query_db("""
            SELECT w.* FROM weather w
            INNER JOIN (
                SELECT city, MAX(fetched_at) as max_time
                FROM weather GROUP BY city
            ) latest ON w.city = latest.city AND w.fetched_at = latest.max_time
            ORDER BY w.temperature DESC
        """)

    return {"status": "success", "count": len(rows), "data": rows}


@app.get("/api/weather/stats", tags=["🌤️ Weather"])
def get_weather_stats():
    """Returns weather statistics — avg, min, max, hottest, coldest."""
    stats = query_db("""
        SELECT 
            ROUND(AVG(temperature), 1) as avg_temp,
            ROUND(MIN(temperature), 1) as min_temp,
            ROUND(MAX(temperature), 1) as max_temp,
            ROUND(AVG(humidity), 0)    as avg_humidity,
            ROUND(AVG(wind_speed), 1)  as avg_wind
        FROM weather
    """, one=True)

    hottest = query_db(
        "SELECT city, temperature FROM weather ORDER BY temperature DESC LIMIT 1", one=True
    )
    coldest = query_db(
        "SELECT city, temperature FROM weather ORDER BY temperature ASC LIMIT 1", one=True
    )

    return {
        "status": "success",
        "data": {
            "averages": stats or {},
            "hottest_city": hottest or {},
            "coldest_city": coldest or {},
        },
    }


@app.get("/api/weather/alerts", tags=["🌤️ Weather"])
def get_weather_alerts():
    """Returns cities with extreme weather conditions."""
    extreme_heat = query_db(
        "SELECT city, temperature, humidity FROM weather WHERE temperature > 35 ORDER BY temperature DESC"
    )
    high_wind = query_db(
        "SELECT city, wind_speed FROM weather WHERE wind_speed > 15 ORDER BY wind_speed DESC"
    )
    high_humidity = query_db(
        "SELECT city, humidity FROM weather WHERE humidity > 85 ORDER BY humidity DESC"
    )

    return {
        "status": "success",
        "alerts": {
            "extreme_heat": {"count": len(extreme_heat), "cities": extreme_heat},
            "high_wind": {"count": len(high_wind), "cities": high_wind},
            "high_humidity": {"count": len(high_humidity), "cities": high_humidity},
        },
    }


# ══════════════════════════════════════════════════════════════════════════
# NEWS ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@app.get("/api/news", tags=["📰 News"])
def get_news(
    category: Optional[str] = Query(None, description="Technology, World, Business, Science"),
    source: Optional[str] = Query(None, description="BBC News, Al Jazeera, NY Times"),
    limit: int = Query(50, ge=1, le=200, description="Max articles"),
):
    """
    Returns news articles with optional filters.
    - /api/news
    - /api/news?category=Technology
    - /api/news?source=BBC News&limit=10
    """
    query = "SELECT * FROM news WHERE 1=1"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)
    if source:
        query += " AND source = ?"
        params.append(source)

    query += " ORDER BY scraped_at DESC LIMIT ?"
    params.append(limit)

    rows = query_db(query, tuple(params))

    return {
        "status": "success",
        "count": len(rows),
        "filters": {"category": category, "source": source, "limit": limit},
        "data": rows,
    }


@app.get("/api/news/search", tags=["📰 News"])
def search_news(
    q: str = Query(..., min_length=2, description="Search keyword"),
):
    """Search news by keyword in headlines and summaries."""
    rows = query_db(
        "SELECT * FROM news WHERE headline LIKE ? OR summary LIKE ? ORDER BY scraped_at DESC LIMIT 20",
        (f"%{q}%", f"%{q}%"),
    )
    return {"status": "success", "query": q, "count": len(rows), "data": rows}


@app.get("/api/news/sources", tags=["📰 News"])
def get_news_sources():
    """Returns all news sources and categories with counts."""
    sources = query_db(
        "SELECT source, COUNT(*) as count FROM news GROUP BY source ORDER BY count DESC"
    )
    categories = query_db(
        "SELECT category, COUNT(*) as count FROM news GROUP BY category ORDER BY count DESC"
    )
    return {"status": "success", "sources": sources, "categories": categories}


@app.get("/api/news/keywords", tags=["📰 News"])
def get_top_keywords(
    n: int = Query(15, ge=5, le=50, description="Number of top keywords"),
):
    """Returns top N trending keywords from news headlines."""
    headlines = query_db("SELECT headline FROM news")
    stop_words = {
        "the", "a", "an", "in", "of", "and", "to", "is", "for", "on",
        "with", "at", "by", "as", "its", "from", "has", "was", "are",
        "be", "this", "that", "will", "not", "or", "but", "-", "—", "|",
        "says", "said", "after", "over", "new", "how", "what", "who",
        "more", "about", "than", "been", "can", "would", "could", "into",
    }
    all_words = " ".join([h["headline"] for h in headlines]).lower().split()
    filtered = [w for w in all_words if w not in stop_words and len(w) > 2]
    top = Counter(filtered).most_common(n)

    return {
        "status": "success",
        "count": len(top),
        "data": [{"keyword": word, "count": count} for word, count in top],
    }


# ══════════════════════════════════════════════════════════════════════════
# PLATFORM ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════

@app.get("/api/stats", tags=["📊 Platform"])
def get_platform_stats():
    """Returns overall platform statistics."""
    conn = get_db()

    total_cities = conn.execute("SELECT COUNT(*) FROM cities").fetchone()[0]
    total_weather = conn.execute("SELECT COUNT(*) FROM weather").fetchone()[0]
    total_news = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]

    news_by_source = dict(
        conn.execute("SELECT source, COUNT(*) FROM news GROUP BY source").fetchall()
    )
    news_by_category = dict(
        conn.execute("SELECT category, COUNT(*) FROM news GROUP BY category").fetchall()
    )

    weather_avg = conn.execute(
        "SELECT ROUND(AVG(temperature),1) FROM weather"
    ).fetchone()[0]

    conn.close()

    return {
        "status": "success",
        "data": {
            "total_cities": total_cities,
            "total_weather_records": total_weather,
            "total_news_articles": total_news,
            "avg_temperature": weather_avg,
            "news_by_source": news_by_source,
            "news_by_category": news_by_category,
            "data_sources": ["CSV File", "Weather API", "News RSS Scraping"],
            "timestamp": datetime.now().isoformat(),
        },
    }


@app.get("/api/logs", tags=["📊 Platform"])
def get_logs(
    limit: int = Query(50, ge=1, le=200),
):
    """Returns pipeline execution logs."""
    logs = query_db(
        "SELECT * FROM pipeline_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
    )
    return {"status": "success", "count": len(logs), "data": logs}


@app.get("/api/health", tags=["📊 Platform"])
def health_check():
    """Health check endpoint — useful for monitoring."""
    try:
        conn = get_db()
        conn.execute("SELECT 1").fetchone()
        conn.close()
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "healthy" if db_status == "connected" else "unhealthy",
        "database": db_status,
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
    }


# ══════════════════════════════════════════════════════════════════════════
# DASHBOARD — VISUALIZATION LAYER (Question 29)
# ══════════════════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse, tags=["🖥️ Dashboard"])
def dashboard(request: Request):
    """Main visualization dashboard with Tailwind CSS UI."""
    conn = get_db()

    # ── Fetch all data ────────────────────────────────────────────────
    cities = conn.execute("SELECT * FROM cities ORDER BY city").fetchall()

    weather = conn.execute("""
        SELECT w.* FROM weather w
        INNER JOIN (
            SELECT city, MAX(fetched_at) as max_time
            FROM weather GROUP BY city
        ) latest ON w.city = latest.city AND w.fetched_at = latest.max_time
        ORDER BY w.temperature DESC
    """).fetchall()

    news = conn.execute(
        "SELECT * FROM news ORDER BY scraped_at DESC LIMIT 30"
    ).fetchall()

    total_cities = len(cities)
    total_news = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]

    news_by_source = dict(
        conn.execute("SELECT source, COUNT(*) FROM news GROUP BY source").fetchall()
    )
    news_by_category = dict(
        conn.execute("SELECT category, COUNT(*) FROM news GROUP BY category").fetchall()
    )

    # ── Top keywords ──────────────────────────────────────────────────
    headlines = conn.execute("SELECT headline FROM news").fetchall()
    stop_words = {
        "the", "a", "an", "in", "of", "and", "to", "is", "for", "on",
        "with", "at", "by", "as", "its", "from", "has", "was", "are",
        "be", "this", "that", "will", "not", "or", "but", "-", "—", "|",
        "says", "said", "after", "over", "new", "how", "what", "who",
    }
    all_words = " ".join([h[0] for h in headlines]).lower().split()
    filtered = [w for w in all_words if w not in stop_words and len(w) > 2]
    top_keywords = Counter(filtered).most_common(10)

    # ── Weather summary ───────────────────────────────────────────────
    weather_summary = {}
    if weather:
        temps = [w["temperature"] for w in weather]
        weather_summary = {
            "avg_temp": round(sum(temps) / len(temps), 1),
            "max_temp": max(temps),
            "min_temp": min(temps),
            "total_records": len(weather),
        }

    # ── Pipeline logs ─────────────────────────────────────────────────
    logs = conn.execute(
        "SELECT * FROM pipeline_logs ORDER BY timestamp DESC LIMIT 5"
    ).fetchall()

    conn.close()

    # ── Render Template ───────────────────────────────────────────────
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "cities": cities,
            "weather": weather,
            "news": news,
            "total_cities": total_cities,
            "total_news": total_news,
            "news_by_source": news_by_source,
            "news_by_category": news_by_category,
            "top_keywords": top_keywords,
            "weather_summary": weather_summary,
            "logs": logs,
        },
    )


# ══════════════════════════════════════════════════════════════════════════
# RUN SERVER
# ══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)