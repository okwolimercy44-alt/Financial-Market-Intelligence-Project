
SELECT
    symbol,
    SUM(volume) AS total_volume,
    ROUND(AVG(volume), 0) AS average_daily_volume,
    MAX(volume) AS highest_daily_volume
FROM market_prices
GROUP BY symbol
ORDER BY total_volume DESC;
