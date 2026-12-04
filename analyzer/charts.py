"""Charts for the analyze command. matplotlib is only imported here, so the
rest of the tool works without it installed."""
from datetime import date

from analyzer import metrics

PORTFOLIO_COLOR = "#257de0"
BENCHMARK_COLOR = "#f47230"
TEXT_COLOR = "#666666"


def plot_report(path, dates, values, bench_name=None, bench_prices=None):
    import matplotlib
    matplotlib.use("Agg")  # write to a file, no window needed
    import matplotlib.pyplot as plt

    x = [date.fromisoformat(d) for d in dates]
    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(10, 6.5), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
    )

    top.plot(x, values, color=PORTFOLIO_COLOR, linewidth=2, label="Portfolio")
    if bench_prices:
        # scale the benchmark so it starts at the same dollar value as the portfolio
        scaled = [p / bench_prices[0] * values[0] for p in bench_prices]
        top.plot(x, scaled, color=BENCHMARK_COLOR, linewidth=2, label=bench_name)
        top.legend(frameon=False, loc="upper left")
    top.set_title(f"Growth of ${values[0]:,.0f}", loc="left")
    top.set_ylabel("Value ($)")

    dd = [d * 100 for d in metrics.drawdown_series(values)]
    bottom.fill_between(x, dd, 0, color=PORTFOLIO_COLOR, alpha=0.25, linewidth=0)
    bottom.plot(x, dd, color=PORTFOLIO_COLOR, linewidth=1.5)
    bottom.set_title("Portfolio drawdown from previous high", loc="left")
    bottom.set_ylabel("Drawdown (%)")

    for ax in (top, bottom):
        ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=TEXT_COLOR)

    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
