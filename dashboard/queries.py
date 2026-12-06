"""
Read-only queries for the dashboard.

Every function here only SELECTs from the existing `market_prices` table
(filled by database/load_market_prices.py). Nothing is written to the
database. The connection comes from config/settings.py, so the dashboard
uses the same credentials as the rest of the project.
"""

import pandas as pd
from sqlalchemy import text

from config.settings import engine


def _read(sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as connection:
        return pd.read_sql(text(sql), connection, params=params or {})


def get_symbols() -> list[str]:
    """All stock symbols that have data in the database."""
    df = _read("SELECT DISTINCT symbol FROM market_prices ORDER BY symbol;")
    return df["symbol"].tolist()


def get_date_range() -> tuple:
    """First and last trading date stored in the database."""
    df = _read("SELECT MIN(date) AS first_date, MAX(date) AS last_date FROM market_prices;")
    return df.loc[0, "first_date"], df.loc[0, "last_date"]


def get_latest_prices() -> pd.DataFrame:
    """The most recent trading day for each stock (same idea as analytics/latest_prices.sql).

    Note: the stored `price_change` / `change_percent` columns come from the
    price API and measure close vs. that day's OPEN. Most market dashboards show
    the change vs. the PREVIOUS day's close, so we also work that out here with
    LAG (same approach as analytics/daily_price_changes.sql).
    """
    sql = """
        WITH with_previous AS (
            SELECT
                symbol, date, open, high, low, close, volume, vwap,
                LAG(close) OVER (PARTITION BY symbol ORDER BY date) AS previous_close
            FROM market_prices
        )
        SELECT DISTINCT ON (symbol)
            symbol, date, open, high, low, close, volume, vwap, previous_close,
            close - previous_close AS day_change,
            (close - previous_close) / previous_close * 100 AS day_change_pct
        FROM with_previous
        ORDER BY symbol, date DESC;
    """
    df = _read(sql)
    num_cols = ["open", "high", "low", "close", "vwap", "previous_close", "day_change", "day_change_pct"]
    df[num_cols] = df[num_cols].astype(float)
    return df


def get_price_history(symbols: list[str], start_date, end_date) -> pd.DataFrame:
    """Daily rows for the chosen stocks between two dates."""
    if not symbols:
        return pd.DataFrame()
    sql = """
        SELECT symbol, date, open, high, low, close, volume, change_percent
        FROM market_prices
        WHERE symbol = ANY(:symbols)
          AND date BETWEEN :start_date AND :end_date
        ORDER BY symbol, date;
    """
    df = _read(sql, {"symbols": list(symbols), "start_date": start_date, "end_date": end_date})
    num_cols = ["open", "high", "low", "close", "change_percent"]
    df[num_cols] = df[num_cols].astype(float)
    df["date"] = pd.to_datetime(df["date"])
    return df
