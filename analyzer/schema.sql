CREATE TABLE IF NOT EXISTS prices (
    ticker TEXT NOT NULL,
    date   TEXT NOT NULL,              -- ISO format: YYYY-MM-DD
    close  REAL NOT NULL CHECK (close > 0),
    PRIMARY KEY (ticker, date)
);

-- Simple daily return for each ticker. The first row per ticker has no
-- previous close, so its return is NULL.
CREATE VIEW IF NOT EXISTS daily_returns AS
SELECT ticker,
       date,
       close / LAG(close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS ret
FROM prices;
