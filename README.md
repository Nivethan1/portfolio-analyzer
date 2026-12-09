# portfolio-analyzer

[![CI](https://github.com/Nivethan1/portfolio-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Nivethan1/portfolio-analyzer/actions/workflows/ci.yml)

A command-line tool that loads daily price history into SQLite and reports
performance and risk metrics for a buy-and-hold portfolio, optionally compared
against a benchmark.

![Growth and drawdown chart](docs/example-report.png)

*Equal-weight AAPL, MSFT, IBM and SBUX, bought in January 2007 and held to March 2016, against the S&P 500.*

## Why I built this

My finance classes covered Sharpe ratio, beta and drawdown, but always in Excel
or from a website. I wanted to build them myself from raw prices, and have a tool I
can actually use to check a portfolio before I put money in: is the return worth
the risk, how bad could it get, and would I be better off just buying the index?

## What it calculates

**Portfolio**

| Metric | Formula |
|---|---|
| Daily return | r_t = V_t / V_(t-1) − 1 |
| Total return | V_end / V_start − 1 |
| Annualized return (CAGR) | (V_end / V_start)^(252 / n) − 1, n = number of daily periods |
| Annualized volatility | sample stdev of daily returns × √252 |
| Sharpe ratio | mean(r − r_f/252) / stdev(r − r_f/252) × √252 |
| Max drawdown | largest fall from a running peak, V_t / max(V_0..V_t) − 1 |

**Against a benchmark**

| Metric | Formula |
|---|---|
| Excess return | CAGR_portfolio − CAGR_benchmark |
| Beta | cov(r_p, r_b) / var(r_b) |
| Tracking error | stdev(r_p − r_b) × √252 |
| Information ratio | mean(r_p − r_b) / stdev(r_p − r_b) × √252 |
| Correlation | Pearson correlation of r_p and r_b |

It also prints each holding's starting and ending weight, return and volatility,
and a correlation matrix of the holdings' daily returns.

The portfolio is buy-and-hold: capital is split by weight on the first day and
never rebalanced, so weights drift toward whatever performed best.

## Usage

Requires Python 3.10+. The analysis itself uses only the standard library;
matplotlib is needed for `--plot`, and pytest for the tests.

```
pip install -r requirements.txt               # matplotlib, only for charts
python scripts/make_sample_data.py            # synthetic prices in data/sample/
python main.py load data/sample/*.csv         # ticker comes from the file name
python main.py tickers                        # what's loaded, date ranges, best/worst day
python main.py analyze --weights "GROW=0.6,SAFE=0.4" --rf 0.04 --benchmark INDEX --plot report.png
```

`--start` and `--end` (YYYY-MM-DD) limit the period analyzed.

For real prices, `python scripts/get_example_data.py` downloads daily data for
AAPL, MSFT, IBM, SBUX and the S&P 500 (GSPC) from 2007 to 2016 into `data/real/`
(from [plotly/datasets](https://github.com/plotly/datasets)). That dataset has one price column
and doesn't say whether it is adjusted for dividends, so treat that example's returns as approximate:

```
python scripts/get_example_data.py
python main.py --db real.db load data/real/*.csv
python main.py --db real.db analyze --weights "AAPL=0.25,MSFT=0.25,IBM=0.25,SBUX=0.25" --benchmark GSPC --rf 0.02
```

To use other tickers, download daily history as CSV (for example from Yahoo Finance
or Stooq) and name each file after its ticker, e.g. `XIU.csv`. The loader uses
`Adj Close` if present, otherwise `Close`.

## How it's built

- `analyzer/schema.sql`: a `prices` table and a `daily_returns` view that
  computes returns in SQL with the `LAG` window function.
- `analyzer/db.py`: CSV loading and date alignment. Only dates where every
  requested ticker has a price are kept, found with `GROUP BY date HAVING COUNT(DISTINCT ticker) = n`.
- `analyzer/metrics.py`: every formula above, written on plain Python lists so
  each one can be checked by hand.
- `analyzer/portfolio.py`: weight parsing/validation and buy-and-hold valuation.
- `analyzer/charts.py`: the growth and drawdown chart.

The sample data generator gives each asset a shared market shock plus its own
shock, so the assets are correlated with INDEX. That gives a sanity check:
GROW is built with a market correlation of 0.70 and beta of about 1.17, and the
tool measures 0.71 and 1.24 on the 504 generated days.

On real data, the S&P 500 series gives a max drawdown of -56.78% from
2007-10-09 to 2009-03-09, which matches the index's well-known 2008 crash
(1565.15 to 676.53 at close).

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

Most tests use small series where the answer can be worked out by hand. Volatility,
correlation and beta are also checked against NumPy.

## Limitations

- **Educational tool, not financial advice.** The numbers describe past prices; they don't predict returns or
  tell you what to buy.

- Long-only, no rebalancing, no transaction costs, dividends only through adjusted close.
- Assumes 252 trading days a year and a constant risk-free rate.
- Dates where any holding or the benchmark is missing a price are skipped.

## Status

Complete for buy-and-hold analysis and maintained. CI runs the test suite on Python 3.10 to 3.13. Issues and small,
well-tested improvements are welcome (for example rebalancing or transaction costs).

## Licence

MIT. See [LICENSE](LICENSE).
