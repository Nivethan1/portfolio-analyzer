"""Performance and risk metrics.

All functions work on plain lists so each formula can be checked by hand.
Conventions:
  - returns are simple returns: r_t = V_t / V_(t-1) - 1
  - 252 trading days per year
  - volatility uses the sample standard deviation (n - 1)
"""
import math
import statistics

TRADING_DAYS = 252


def simple_returns(values):
    if len(values) < 2:
        raise ValueError("need at least two values to compute returns")
    return [values[i] / values[i - 1] - 1 for i in range(1, len(values))]


def total_return(values):
    return values[-1] / values[0] - 1


def annualized_return(values, periods_per_year=TRADING_DAYS):
    """Compound annual growth rate: (V_end / V_start) ** (1 / years) - 1."""
    periods = len(values) - 1
    if periods < 1:
        raise ValueError("need at least two values")
    years = periods / periods_per_year
    return (values[-1] / values[0]) ** (1 / years) - 1


def annualized_volatility(returns, periods_per_year=TRADING_DAYS):
    return statistics.stdev(returns) * math.sqrt(periods_per_year)


def sharpe_ratio(returns, risk_free_rate=0.0, periods_per_year=TRADING_DAYS):
    """Annualized Sharpe ratio from periodic returns.

    risk_free_rate is an annual rate (0.04 = 4%). It is converted to a
    per-period rate, subtracted from each return, and the mean/stdev of the
    excess returns is scaled by sqrt(periods_per_year).
    """
    rf = risk_free_rate / periods_per_year
    excess = [r - rf for r in returns]
    sd = statistics.stdev(excess)
    if sd == 0:
        raise ValueError("returns have zero volatility; Sharpe ratio is undefined")
    return statistics.mean(excess) / sd * math.sqrt(periods_per_year)


def max_drawdown(values):
    """Largest peak-to-trough decline.

    Returns (drawdown, peak_index, trough_index). drawdown is negative,
    e.g. -0.25 means the value fell 25% from its previous high.
    """
    peak_value = values[0]
    peak_idx = 0
    worst = 0.0
    worst_peak, worst_trough = 0, 0
    for i, v in enumerate(values):
        if v > peak_value:
            peak_value = v
            peak_idx = i
        dd = v / peak_value - 1
        if dd < worst:
            worst = dd
            worst_peak, worst_trough = peak_idx, i
    return worst, worst_peak, worst_trough


def beta(returns, benchmark_returns):
    """Sensitivity to the benchmark: cov(r_p, r_b) / var(r_b)."""
    if len(returns) != len(benchmark_returns):
        raise ValueError("series must be the same length")
    var_b = statistics.variance(benchmark_returns)
    if var_b == 0:
        raise ValueError("benchmark has zero variance; beta is undefined")
    return statistics.covariance(returns, benchmark_returns) / var_b


def active_returns(returns, benchmark_returns):
    if len(returns) != len(benchmark_returns):
        raise ValueError("series must be the same length")
    return [r - b for r, b in zip(returns, benchmark_returns)]


def tracking_error(returns, benchmark_returns, periods_per_year=TRADING_DAYS):
    """Annualized stdev of the daily difference between portfolio and benchmark."""
    diff = active_returns(returns, benchmark_returns)
    return statistics.stdev(diff) * math.sqrt(periods_per_year)


def information_ratio(returns, benchmark_returns, periods_per_year=TRADING_DAYS):
    """Average active return per unit of tracking error, annualized."""
    diff = active_returns(returns, benchmark_returns)
    sd = statistics.stdev(diff)
    # Rounding can leave a tiny nonzero stdev when the portfolio is the benchmark
    if sd < 1e-12:
        raise ValueError("portfolio matches the benchmark exactly; information ratio is undefined")
    return statistics.mean(diff) / sd * math.sqrt(periods_per_year)


def drawdown_series(values):
    """Drawdown at every point: V_t / max(V_0..V_t) - 1 (0 at a new high)."""
    peak = values[0]
    out = []
    for v in values:
        peak = max(peak, v)
        out.append(v / peak - 1)
    return out


def correlation(xs, ys):
    """Pearson correlation coefficient."""
    if len(xs) != len(ys):
        raise ValueError("series must be the same length")
    mx, my = statistics.mean(xs), statistics.mean(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    var_x = sum((x - mx) ** 2 for x in xs)
    var_y = sum((y - my) ** 2 for y in ys)
    if var_x == 0 or var_y == 0:
        raise ValueError("correlation is undefined for a constant series")
    return cov / math.sqrt(var_x * var_y)


def correlation_matrix(returns_by_ticker):
    """{ticker: [returns]} -> {ticker: {ticker: correlation}}."""
    tickers = list(returns_by_ticker)
    matrix = {t: {} for t in tickers}
    for i, a in enumerate(tickers):
        matrix[a][a] = 1.0
        for b in tickers[i + 1:]:
            c = correlation(returns_by_ticker[a], returns_by_ticker[b])
            matrix[a][b] = matrix[b][a] = c
    return matrix
