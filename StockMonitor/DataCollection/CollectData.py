import requests
from bs4 import BeautifulSoup
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk
import sqlite3
from pathlib import Path
import yaml

config_path = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(config_path.read_text())
DB_PATH = str(Path(__file__).parent / config["database_path"])

def get_article_text(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/116.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=5)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Exemplo simples: pega todo texto dentro de <p>
        paragraphs = soup.find_all("p")
        text = " ".join([p.get_text() for p in paragraphs])
        return text
    except Exception as e:
        print(f"Erro ao acessar {url}: {e}")
        return ""


#nltk.download('vader_lexicon')

sia = SentimentIntensityAnalyzer()

def analyze_sentiment(text):
    if not text:
        return 0.0  # neutro
    score = sia.polarity_scores(text)['compound']
    return score  # entre -1 (negativo) e +1 (positivo)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Seleciona notícias sem sentiment
cur.execute("SELECT id, link FROM news_data WHERE sentiment IS NULL OR sentiment = ''")
rows = cur.fetchall()
print("\nRows to process:", len(rows), "\n")

for news_id, link in rows:
    print("Processando notícia ID:", news_id)
    text = get_article_text(link)
    sentiment_score = analyze_sentiment(text)
    cur.execute("UPDATE news_data SET sentiment = ? WHERE id = ?", (sentiment_score, news_id))
    print(f"Notícia {news_id}: sentiment = {sentiment_score}")

conn.commit()
conn.close()
