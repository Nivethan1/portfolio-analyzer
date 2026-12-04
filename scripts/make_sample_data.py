"""Generate synthetic daily price CSVs for testing and demos.

Each series is driven by a shared market shock plus its own shock, so the
assets are correlated with INDEX the way real stocks are correlated with the
market. A fixed seed makes the output reproducible. These are not real
securities.
"""
import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"

# ticker: (start price, annual drift, annual volatility, market exposure)
# market exposure is the share of the daily shock that comes from the market
SERIES = {
    "INDEX": (400.0, 0.08, 0.18, 1.0),
    "GROW": (50.0, 0.12, 0.30, 0.7),
    "SAFE": (100.0, 0.04, 0.08, 0.3),
}


def business_days(start, count):
    d = start
    while count > 0:
        if d.weekday() < 5:
            yield d
            count -= 1
        d += timedelta(days=1)


def main(days=504, seed=42):
    rng = random.Random(seed)
    dates = list(business_days(date(2024, 1, 2), days))
    dt = 1 / 252

    prices = {t: [params[0]] for t, params in SERIES.items()}
    for _ in range(days - 1):
        market = rng.gauss(0, 1)
        for ticker, (_, mu, sigma, exposure) in SERIES.items():
            own = rng.gauss(0, 1)
            # mixing two independent N(0,1) shocks this way keeps the variance at 1
            shock = exposure * market + math.sqrt(1 - exposure**2) * own
            last = prices[ticker][-1]
            prices[ticker].append(
                last * math.exp((mu - 0.5 * sigma**2) * dt + sigma * math.sqrt(dt) * shock)
            )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for ticker, series in prices.items():
        path = OUT_DIR / f"{ticker}.csv"
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Close"])
            for d, p in zip(dates, series):
                writer.writerow([d.isoformat(), f"{p:.4f}"])
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
