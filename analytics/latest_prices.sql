
-- Retrieve the latest available market record for each stock

SELECT DISTINCT ON (symbol)
    symbol,
    date,
    close,
    volume
FROM market_prices
ORDER BY symbol, date DESC;
