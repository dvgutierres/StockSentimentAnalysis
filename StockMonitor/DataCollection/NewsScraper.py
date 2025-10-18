import os
import yaml
import sqlite3
from pathlib import Path
import requests

# --- 1️⃣ Carrega configurações ---
config_path = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(config_path.read_text())

DB_PATH = str(Path(__file__).parent / config["database_path"])
TICKERS = config["tickers"]
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# --- 2️⃣ Função para criar tabela ---
def create_table():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS news_data (
        id TEXT PRIMARY KEY,
        ticker TEXT,
        title TEXT,
        description TEXT,
        link TEXT,
        pub_date TEXT,
        source_name TEXT,
        image_url TEXT,
        country TEXT,
        category TEXT
    )
    """)
    conn.commit()
    conn.close()

# --- 3️⃣ Função para coletar notícias ---
def fetch_news_for_ticker(ticker):
    if not NEWS_API_KEY:
        print("⚠️ NEWS_API_KEY não fornecida. Pulando coleta de notícias.")
        return []

    url = f"https://newsdata.io/api/1/news?apikey={NEWS_API_KEY}&q={ticker}&country=us&language=en"
    try:
        resp = requests.get(url)
        data = resp.json()
    except Exception as e:
        print(f"Erro ao acessar API para {ticker}: {e}")
        return []

    if "results" not in data:
        print(f"⚠️ Nenhum resultado para {ticker}")
        return []

    news_items = []
    for item in data["results"]:
        news_items.append({
            "id": item.get("article_id"),
            "ticker": ticker,
            "title": item.get("title"),
            "description": item.get("description"),
            "link": item.get("link"),
            "pub_date": item.get("pubDate"),
            "source_name": item.get("source_name"),
            "image_url": item.get("image_url"),
            "country": ", ".join(item.get("country", [])) if item.get("country") else None,
            "category": ", ".join(item.get("category", [])) if item.get("category") else None
        })
    return news_items

# --- 4️⃣ Função para salvar notícias ---
def save_news(news_items):
    if not news_items:
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for item in news_items:
        try:
            cur.execute("""
            INSERT OR IGNORE INTO news_data
            (id, ticker, title, description, link, pub_date, source_name, image_url, country, category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item["id"], item["ticker"], item["title"], item["description"], item["link"],
                item["pub_date"], item["source_name"], item["image_url"], item["country"], item["category"]
            ))
        except Exception as e:
            print(f"Erro ao inserir notícia {item['id']}: {e}")

    conn.commit()
    conn.close()
    print(f"✅ {len(news_items)} notícias salvas.")

create_table()
for ticker in TICKERS:
    print(f"📡 Coletando notícias para {ticker}...")
    news_items = fetch_news_for_ticker(ticker)
    save_news(news_items)
