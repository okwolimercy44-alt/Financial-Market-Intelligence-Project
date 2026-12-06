
SELECT
    symbol,
    date,
    close,
    LAG(close) OVER (
        PARTITION BY symbol
        ORDER BY date
    ) AS previous_close,
    close - LAG(close) OVER (
        PARTITION BY symbol
        ORDER BY date
    ) AS daily_change
FROM market_prices
ORDER BY symbol, date DESC;
