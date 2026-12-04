"""Download real daily prices (AAPL, MSFT, IBM, SBUX and the S&P 500 index,
2007-2016) from Plotly's public datasets repo and split them into one CSV per
ticker in data/real/, ready for `python main.py load data/real/*.csv`.
"""
import csv
import io
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/plotly/datasets/master/stockdata.csv"
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "real"


def main():
    with urllib.request.urlopen(URL, timeout=30) as resp:
        text = resp.read().decode("utf-8")

    rows = list(csv.DictReader(io.StringIO(text)))
    tickers = [c for c in rows[0] if c != "Date"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # The source has one column per ticker; the loader expects one file per ticker
    for t in tickers:
        path = OUT_DIR / f"{t}.csv"
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Close"])
            for r in rows:
                writer.writerow([r["Date"], r[t]])
        print(f"wrote {path} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
