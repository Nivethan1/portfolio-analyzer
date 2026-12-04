import math

import pytest

from analyzer import metrics


def test_simple_returns():
    r = metrics.simple_returns([100, 110, 99])
    assert r == pytest.approx([0.10, -0.10])


def test_total_return():
    assert metrics.total_return([100, 110, 99, 121]) == pytest.approx(0.21)


def test_annualized_return_two_years_of_ten_percent():
    # 100 -> 110 -> 121 with one period per year is exactly 10% per year
    assert metrics.annualized_return([100, 110, 121], periods_per_year=1) == pytest.approx(0.10)


def test_annualized_return_half_year():
    # 5% gain over 126 trading days (half a year) -> 1.05^2 - 1 = 10.25%
    values = [100.0] * 126 + [105.0]
    assert metrics.annualized_return(values) == pytest.approx(0.1025)


def test_annualized_volatility_by_hand():
    # sample stdev of [0.01, -0.01] = sqrt((0.0001 + 0.0001) / 1) = 0.0141421...
    vol = metrics.annualized_volatility([0.01, -0.01])
    assert vol == pytest.approx(math.sqrt(0.0002) * math.sqrt(252))


def test_sharpe_by_hand():
    returns = [0.02, 0.00, 0.01]  # mean 0.01, sample stdev 0.01
    assert metrics.sharpe_ratio(returns) == pytest.approx(math.sqrt(252))


def test_sharpe_subtracts_risk_free_rate():
    returns = [0.02, 0.00, 0.01]
    # rf of 2.52% a year = 0.0001 a day, which lowers the mean excess return to 0.0099
    expected = 0.0099 / 0.01 * math.sqrt(252)
    assert metrics.sharpe_ratio(returns, risk_free_rate=0.0252) == pytest.approx(expected)


def test_sharpe_zero_volatility_raises():
    with pytest.raises(ValueError):
        metrics.sharpe_ratio([0.01, 0.01, 0.01])


def test_max_drawdown_finds_worst_peak_to_trough():
    values = [100, 120, 90, 110, 130, 104, 140]
    dd, peak, trough = metrics.max_drawdown(values)
    # 120 -> 90 is -25%, 130 -> 104 is -20%; the first is worse
    assert dd == pytest.approx(-0.25)
    assert (peak, trough) == (1, 2)


def test_max_drawdown_rising_series_is_zero():
    assert metrics.max_drawdown([1, 2, 3])[0] == 0.0


def test_correlation_perfect_positive_and_negative():
    xs = [1.0, 2.0, 4.0, 3.0]
    assert metrics.correlation(xs, [2 * x + 1 for x in xs]) == pytest.approx(1.0)
    assert metrics.correlation(xs, [-x for x in xs]) == pytest.approx(-1.0)


def test_matches_numpy():
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(0)
    a = rng.normal(0.0005, 0.01, 300)
    b = 0.5 * a + rng.normal(0, 0.01, 300)
    assert metrics.annualized_volatility(list(a)) == pytest.approx(np.std(a, ddof=1) * np.sqrt(252))
    assert metrics.correlation(list(a), list(b)) == pytest.approx(np.corrcoef(a, b)[0, 1])


def test_beta_of_scaled_benchmark():
    bench = [0.01, -0.02, 0.015, 0.0, -0.005]
    assert metrics.beta([2 * b for b in bench], bench) == pytest.approx(2.0)
    assert metrics.beta([-0.5 * b for b in bench], bench) == pytest.approx(-0.5)


def test_beta_by_hand():
    # b = [0.01, 0.03], mean 0.02, sample var = 0.0002
    # p = [0.00, 0.06], mean 0.03, sample cov = ((-0.01)(-0.03) + (0.01)(0.03)) / 1 = 0.0006
    assert metrics.beta([0.00, 0.06], [0.01, 0.03]) == pytest.approx(3.0)


def test_tracking_error_and_information_ratio_by_hand():
    port = [0.03, 0.01, 0.02]
    bench = [0.01, 0.01, 0.01]
    # active returns [0.02, 0.00, 0.01]: mean 0.01, sample stdev 0.01
    assert metrics.tracking_error(port, bench) == pytest.approx(0.01 * math.sqrt(252))
    assert metrics.information_ratio(port, bench) == pytest.approx(math.sqrt(252))


def test_tracking_error_is_zero_when_matching_benchmark():
    r = [0.01, -0.02, 0.03]
    assert metrics.tracking_error(r, r) == 0.0
    with pytest.raises(ValueError):
        metrics.information_ratio(r, r)
    # same series with floating-point noise, as happens when returns come from portfolio values
    noisy = [x + 1e-17 * (i % 2) for i, x in enumerate(r)]
    with pytest.raises(ValueError):
        metrics.information_ratio(noisy, r)


def test_beta_matches_numpy():
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(1)
    b = rng.normal(0.0004, 0.01, 250)
    p = 1.3 * b + rng.normal(0, 0.005, 250)
    expected = np.cov(p, b, ddof=1)[0, 1] / np.var(b, ddof=1)
    assert metrics.beta(list(p), list(b)) == pytest.approx(expected)


def test_correlation_matrix_is_symmetric_with_unit_diagonal():
    data = {"A": [0.01, 0.02, -0.01, 0.0], "B": [0.02, 0.04, -0.02, 0.0], "C": [-0.01, 0.0, 0.03, 0.01]}
    m = metrics.correlation_matrix(data)
    assert all(m[t][t] == 1.0 for t in data)
    assert m["A"]["B"] == pytest.approx(1.0)
    assert m["A"]["C"] == m["C"]["A"]
    assert m["B"]["C"] == pytest.approx(metrics.correlation(data["B"], data["C"]))


def test_drawdown_series_by_hand():
    dd = metrics.drawdown_series([100, 120, 90, 130, 117])
    assert dd == pytest.approx([0, 0, -0.25, 0, -0.10])
    assert min(dd) == pytest.approx(metrics.max_drawdown([100, 120, 90, 130, 117])[0])
