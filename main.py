import argparse
from pathlib import Path

from analyzer import db, metrics
from analyzer.portfolio import buy_and_hold_values, parse_weights

DEFAULT_DB = "portfolio.db"


def cmd_load(args):
    conn = db.connect(args.db)
    for path in args.csv:
        ticker = Path(path).stem.upper()
        count = db.load_csv(conn, ticker, path)
        print(f"Loaded {count} rows for {ticker}")


def cmd_tickers(args):
    rows = db.ticker_summary(db.connect(args.db))
    if not rows:
        print("No data loaded. Use: python main.py load <csv files>")
        return
    print(f"{'Ticker':<8}{'Days':>6}  {'First':<12}{'Last':<12}{'Best day':>10}{'Worst day':>11}")
    for ticker, days, first, last, best, worst in rows:
        print(f"{ticker:<8}{days:>6}  {first:<12}{last:<12}{best:>10.2%}{worst:>11.2%}")


def cmd_analyze(args):
    conn = db.connect(args.db)
    weights = parse_weights(args.weights)
    tickers = list(weights)
    bench = args.benchmark.upper() if args.benchmark else None
    if bench and bench not in tickers:
        tickers.append(bench)

    # The benchmark is aligned with the holdings so every series covers the same days
    dates, prices = db.aligned_prices(conn, tickers, args.start, args.end)
    values = buy_and_hold_values({t: prices[t] for t in weights}, weights, args.initial)
    returns = metrics.simple_returns(values)
    mdd, peak, trough = metrics.max_drawdown(values)

    print(f"Period:             {dates[0]} to {dates[-1]} ({len(dates)} trading days)")
    print(f"Holdings:           " + ", ".join(f"{t} {w:.0%}" for t, w in weights.items()))
    print(f"Start value:        {values[0]:,.2f}")
    print(f"End value:          {values[-1]:,.2f}")
    print(f"Total return:       {metrics.total_return(values):.2%}")
    print(f"Annualized return:  {metrics.annualized_return(values):.2%}")
    print(f"Annualized vol:     {metrics.annualized_volatility(returns):.2%}")
    print(f"Sharpe ratio:       {metrics.sharpe_ratio(returns, args.rf):.2f}  (rf = {args.rf:.2%})")
    print(f"Max drawdown:       {mdd:.2%}  ({dates[peak]} to {dates[trough]})")

    print_holdings(weights, prices, values)
    if len(weights) > 1:
        print_correlations({t: metrics.simple_returns(prices[t]) for t in weights})
    if bench:
        print_benchmark(bench, prices[bench], values, returns)

    if args.plot:
        from analyzer.charts import plot_report
        plot_report(args.plot, dates, values, bench, prices[bench] if bench else None)
        print(f"\nSaved chart to {args.plot}")


def print_holdings(weights, prices, values):
    print()
    print(f"{'Ticker':<8}{'Start wt':>10}{'End wt':>10}{'Ann. return':>13}{'Ann. vol':>11}")
    for t, w in weights.items():
        p = prices[t]
        # buy-and-hold: the money in each holding grows with its own price,
        # so weights drift toward whatever performed best
        end_weight = values[0] * w * (p[-1] / p[0]) / values[-1]
        print(f"{t:<8}{w:>10.1%}{end_weight:>10.1%}"
              f"{metrics.annualized_return(p):>13.2%}"
              f"{metrics.annualized_volatility(metrics.simple_returns(p)):>11.2%}")


def print_correlations(returns_by_ticker):
    matrix = metrics.correlation_matrix(returns_by_ticker)
    tickers = list(matrix)
    print()
    print("Correlation of daily returns")
    print(" " * 8 + "".join(f"{t:>8}" for t in tickers))
    for a in tickers:
        print(f"{a:<8}" + "".join(f"{matrix[a][b]:>8.2f}" for b in tickers))


def print_benchmark(bench, bench_prices, values, returns):
    bench_returns = metrics.simple_returns(bench_prices)
    excess = metrics.annualized_return(values) - metrics.annualized_return(bench_prices)
    print()
    print(f"Benchmark: {bench}")
    print(f"Benchmark ann. return: {metrics.annualized_return(bench_prices):.2%}")
    print(f"Excess ann. return:    {excess:+.2%}")
    print(f"Beta:                  {metrics.beta(returns, bench_returns):.2f}")
    print(f"Correlation:           {metrics.correlation(returns, bench_returns):.2f}")
    print(f"Tracking error:        {metrics.tracking_error(returns, bench_returns):.2%}")
    try:
        print(f"Information ratio:     {metrics.information_ratio(returns, bench_returns):.2f}")
    except ValueError:
        print("Information ratio:     n/a (portfolio is identical to the benchmark)")


def main():
    parser = argparse.ArgumentParser(description="Analyze portfolio performance and risk")
    parser.add_argument("--db", default=DEFAULT_DB, help="SQLite database file")
    sub = parser.add_subparsers(dest="command", required=True)

    load = sub.add_parser("load", help="load price CSVs (ticker taken from file name)")
    load.add_argument("csv", nargs="+")
    load.set_defaults(func=cmd_load)

    tickers = sub.add_parser("tickers", help="list loaded tickers and their date ranges")
    tickers.set_defaults(func=cmd_tickers)

    analyze = sub.add_parser("analyze", help="report metrics for a portfolio")
    analyze.add_argument("--weights", required=True, help='e.g. "AAA=0.6,BBB=0.4"')
    analyze.add_argument("--rf", type=float, default=0.0, help="annual risk-free rate, e.g. 0.04")
    analyze.add_argument("--benchmark", help="ticker to compare against, e.g. INDEX")
    analyze.add_argument("--plot", metavar="FILE", help="save a chart, e.g. report.png (needs matplotlib)")
    analyze.add_argument("--initial", type=float, default=10_000.0)
    analyze.add_argument("--start")
    analyze.add_argument("--end")
    analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, FileNotFoundError, ImportError) as e:
        parser.exit(1, f"error: {e}\n")


if __name__ == "__main__":
    main()
