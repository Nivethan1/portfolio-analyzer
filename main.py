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

    if bench:
        print_benchmark(bench, prices[bench], values, returns)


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

    analyze = sub.add_parser("analyze", help="report metrics for a portfolio")
    analyze.add_argument("--weights", required=True, help='e.g. "AAA=0.6,BBB=0.4"')
    analyze.add_argument("--rf", type=float, default=0.0, help="annual risk-free rate, e.g. 0.04")
    analyze.add_argument("--benchmark", help="ticker to compare against, e.g. INDEX")
    analyze.add_argument("--initial", type=float, default=10_000.0)
    analyze.add_argument("--start")
    analyze.add_argument("--end")
    analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, FileNotFoundError) as e:
        parser.exit(1, f"error: {e}\n")


if __name__ == "__main__":
    main()
