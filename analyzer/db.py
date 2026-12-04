import csv
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA_PATH.read_text())
    return conn


def load_csv(conn, ticker, csv_path):
    """Load a CSV of daily prices for one ticker.

    Expects a Date column and either "Adj Close" or "Close". Adjusted close
    is preferred because it accounts for dividends and splits.
    Returns the number of rows loaded.
    """
    rows = []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        if "Date" not in reader.fieldnames:
            raise ValueError(f"{csv_path}: missing Date column")
        if "Adj Close" in reader.fieldnames:
            price_col = "Adj Close"
        elif "Close" in reader.fieldnames:
            price_col = "Close"
        else:
            raise ValueError(f"{csv_path}: missing Close or Adj Close column")

        for line in reader:
            value = line[price_col].strip()
            if value in ("", "null"):
                continue  # Yahoo exports sometimes contain empty rows
            rows.append((ticker.upper(), line["Date"].strip(), float(value)))

    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO prices (ticker, date, close) VALUES (?, ?, ?)",
            rows,
        )
    return len(rows)


def list_tickers(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM prices ORDER BY ticker")]


def ticker_summary(conn):
    """One row per ticker: days of data, date range, and best/worst single day."""
    query = """
        SELECT p.ticker, p.days, p.first_date, p.last_date, r.best, r.worst
        FROM (SELECT ticker, COUNT(*) AS days, MIN(date) AS first_date, MAX(date) AS last_date
              FROM prices GROUP BY ticker) AS p
        JOIN (SELECT ticker, MAX(ret) AS best, MIN(ret) AS worst
              FROM daily_returns GROUP BY ticker) AS r
          ON r.ticker = p.ticker
        ORDER BY p.ticker
    """
    return conn.execute(query).fetchall()


def aligned_prices(conn, tickers, start=None, end=None):
    """Return (dates, {ticker: [close, ...]}) using only dates where every
    ticker has a price, so the series can be compared day by day."""
    tickers = [t.upper() for t in tickers]
    placeholders = ",".join("?" for _ in tickers)
    params = list(tickers)

    date_filter = ""
    if start:
        date_filter += " AND date >= ?"
        params.append(start)
    if end:
        date_filter += " AND date <= ?"
        params.append(end)

    query = f"""
        SELECT date FROM prices
        WHERE ticker IN ({placeholders}){date_filter}
        GROUP BY date
        HAVING COUNT(DISTINCT ticker) = ?
        ORDER BY date
    """
    dates = [r[0] for r in conn.execute(query, params + [len(tickers)])]
    if not dates:
        raise ValueError("no overlapping dates for the requested tickers")

    prices = {}
    for t in tickers:
        lookup = dict(conn.execute(
            "SELECT date, close FROM prices WHERE ticker = ?", (t,)
        ).fetchall())
        prices[t] = [lookup[d] for d in dates]
    return dates, prices
