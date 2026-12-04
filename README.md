# portfolio-analyzer

A command-line tool that loads daily price history into SQLite and reports
performance and risk metrics for a buy-and-hold portfolio.

> Work in progress. Benchmark comparison, correlation matrix and charts are next.

## What it calculates

| Metric | Formula |
|---|---|
| Daily return | r_t = V_t / V_(t-1) − 1 |
| Total return | V_end / V_start − 1 |
| Annualized return (CAGR) | (V_end / V_start)^(252 / n) − 1, n = number of daily periods |
| Annualized volatility | sample stdev of daily returns × √252 |
| Sharpe ratio | mean(r − r_f/252) / stdev(r − r_f/252) × √252 |
| Max drawdown | largest fall from a running peak, V_t / max(V_0..V_t) − 1 |

The portfolio is buy-and-hold: capital is split by weight on the first day and
never rebalanced, so weights drift with prices.

## Usage

Requires Python 3.10+. No third-party packages are needed to run it; tests use pytest.

```
python scripts/make_sample_data.py            # synthetic prices in data/sample/
python main.py load data/sample/*.csv         # ticker comes from the file name
python main.py analyze --weights "GROW=0.6,SAFE=0.4" --rf 0.04
```

To use real data, download daily history as CSV (for example from Yahoo Finance
or Stooq) and name each file after its ticker, e.g. `XIU.csv`. The loader uses
`Adj Close` if present, otherwise `Close`.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

Most tests use small series where the answer can be worked out by hand. One test
checks volatility and correlation against NumPy.

## Limitations

- Long-only, no rebalancing, no transaction costs or taxes.
- Assumes 252 trading days a year.
- Dates where any holding is missing a price are skipped.
