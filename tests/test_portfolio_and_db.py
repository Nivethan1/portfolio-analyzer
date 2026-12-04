import pytest

from analyzer import db
from analyzer.portfolio import buy_and_hold_values, parse_weights, validate_weights


def test_parse_weights():
    assert parse_weights("aaa=0.6, BBB=0.4") == {"AAA": 0.6, "BBB": 0.4}


@pytest.mark.parametrize("weights", [{}, {"A": 0.5}, {"A": 1.2, "B": -0.2}])
def test_invalid_weights(weights):
    with pytest.raises(ValueError):
        validate_weights(weights)


def test_buy_and_hold_by_hand():
    # $500 buys 50 shares of A at 10 and 50 shares of B at 10.
    # A doubles, B is flat: 50*20 + 50*10 = 1500
    prices = {"A": [10, 20], "B": [10, 10]}
    values = buy_and_hold_values(prices, {"A": 0.5, "B": 0.5}, initial=1000)
    assert values == pytest.approx([1000, 1500])


def write_csv(path, header, rows):
    path.write_text(header + "\n" + "\n".join(rows) + "\n")


def test_load_prefers_adjusted_close(tmp_path):
    f = tmp_path / "aaa.csv"
    write_csv(f, "Date,Close,Adj Close", ["2024-01-02,10,9.5", "2024-01-03,11,10.5"])
    conn = db.connect()
    assert db.load_csv(conn, "aaa", f) == 2
    closes = [r[0] for r in conn.execute("SELECT close FROM prices ORDER BY date")]
    assert closes == [9.5, 10.5]


def test_load_rejects_missing_price_column(tmp_path):
    f = tmp_path / "bad.csv"
    write_csv(f, "Date,Volume", ["2024-01-02,100"])
    with pytest.raises(ValueError):
        db.load_csv(db.connect(), "BAD", f)


def test_aligned_prices_drops_dates_missing_for_any_ticker(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    write_csv(a, "Date,Close", ["2024-01-02,10", "2024-01-03,11", "2024-01-04,12"])
    write_csv(b, "Date,Close", ["2024-01-02,20", "2024-01-04,22"])
    conn = db.connect()
    db.load_csv(conn, "A", a)
    db.load_csv(conn, "B", b)
    dates, prices = db.aligned_prices(conn, ["A", "B"])
    assert dates == ["2024-01-02", "2024-01-04"]
    assert prices == {"A": [10, 12], "B": [20, 22]}


def test_daily_returns_view(tmp_path):
    f = tmp_path / "a.csv"
    write_csv(f, "Date,Close", ["2024-01-02,100", "2024-01-03,110", "2024-01-04,99"])
    conn = db.connect()
    db.load_csv(conn, "A", f)
    rets = [r[0] for r in conn.execute("SELECT ret FROM daily_returns ORDER BY date")]
    assert rets[0] is None
    assert rets[1:] == pytest.approx([0.10, -0.10])


def test_ticker_summary(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    write_csv(a, "Date,Close", ["2024-01-02,100", "2024-01-03,110", "2024-01-04,99"])
    write_csv(b, "Date,Close", ["2024-01-03,50", "2024-01-04,51"])
    conn = db.connect()
    db.load_csv(conn, "A", a)
    db.load_csv(conn, "B", b)
    rows = db.ticker_summary(conn)
    assert [r[:4] for r in rows] == [
        ("A", 3, "2024-01-02", "2024-01-04"),
        ("B", 2, "2024-01-03", "2024-01-04"),
    ]
    assert rows[0][4:] == pytest.approx((0.10, -0.10))
    assert rows[1][4:] == pytest.approx((0.02, 0.02))
