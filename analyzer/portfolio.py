def parse_weights(text):
    """Parse "AAA=0.6,BBB=0.4" into {"AAA": 0.6, "BBB": 0.4}."""
    weights = {}
    for part in text.split(","):
        if "=" not in part:
            raise ValueError(f"bad weight '{part}', expected TICKER=WEIGHT")
        ticker, value = part.split("=", 1)
        weights[ticker.strip().upper()] = float(value)
    return weights


def validate_weights(weights, tolerance=1e-6):
    if not weights:
        raise ValueError("portfolio has no holdings")
    for ticker, w in weights.items():
        if w < 0:
            raise ValueError(f"negative weight for {ticker} (short positions not supported)")
    total = sum(weights.values())
    if abs(total - 1.0) > tolerance:
        raise ValueError(f"weights sum to {total:.4f}, expected 1.0")


def buy_and_hold_values(prices, weights, initial=10_000.0):
    """Daily portfolio value when the initial capital is split by weight on
    day one and never rebalanced.

    prices: {ticker: [close, ...]} with all lists aligned on the same dates.
    """
    validate_weights(weights)
    shares = {t: initial * w / prices[t][0] for t, w in weights.items()}
    n_days = len(next(iter(prices.values())))
    return [sum(shares[t] * prices[t][day] for t in shares) for day in range(n_days)]
