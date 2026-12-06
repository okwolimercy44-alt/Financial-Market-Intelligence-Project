
SELECT
    symbol,
    MAX(close) AS highest_close,
    MIN(close) AS lowest_close,
    ROUND(AVG(close), 2) AS average_close
FROM market_prices
GROUP BY symbol
ORDER BY symbol;
