import sqlite3
import yaml
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf

config_path = Path(__file__).parent / "config.yaml"
config = yaml.safe_load(config_path.read_text())

DB_PATH = str(Path(__file__).parent / config["database_path"])
TICKERS = config["tickers"]

# --- 1️⃣ Criar tabela ---
def create_table():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS market_data (
        Date TEXT,
        Ticker TEXT,
        Open REAL,
        High REAL,
        Low REAL,
        Close REAL,
        Volume INTEGER,
        PRIMARY KEY (Date, Ticker)
    )
    """)
    conn.commit()
    conn.close()

# --- 2️⃣ Função para coletar dados de um ticker ---
def fetch_market_data(ticker, days=5):
    end = datetime.now()
    start = end - timedelta(days=days)
    df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=False)

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]

    df.reset_index(inplace=True)
    df["Ticker"] = ticker

    # Garantir colunas corretas
    expected_cols = ["Date", "Ticker", "Open", "High", "Low", "Close", "Volume"]
    for c in expected_cols:
        if c not in df.columns:
            df[c] = pd.NA

    return df[expected_cols]

# --- 3️⃣ Função para salvar no SQLite ---
def save_to_sql(df):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for _, row in df.iterrows():
        try:
            cur.execute("""
            INSERT OR IGNORE INTO market_data
            (Date, Ticker, Open, High, Low, Close, Volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                row["Date"].strftime("%Y-%m-%d"), row["Ticker"], row["Open"], row["High"], 
                row["Low"], row["Close"], row["Volume"]
            ))
        except Exception as e:
            print(f"Erro ao inserir {row['Ticker']} {row['Date']}: {e}")

    conn.commit()
    conn.close()
    print(f"✅ {len(df)} registros salvos.")


create_table()

for ticker in TICKERS:
    print(f"Coletando dados para {ticker}...")
    data = fetch_market_data(ticker, days=5)
    save_to_sql(data)