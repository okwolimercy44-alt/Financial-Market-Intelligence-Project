
from sqlalchemy import text

from config.settings import engine


def create_tables():
    query = """
    CREATE TABLE IF NOT EXISTS market_prices (
        symbol VARCHAR(10) NOT NULL,
        date DATE NOT NULL,
        open NUMERIC(18, 6),
        high NUMERIC(18, 6),
        low NUMERIC(18, 6),
        close NUMERIC(18, 6),
        volume BIGINT,
        price_change NUMERIC(18, 6),
        change_percent NUMERIC(18, 6),
        vwap NUMERIC(18, 6),
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (symbol, date)
    );
    """

    with engine.begin() as connection:
        connection.execute(text(query))

    print("market_prices table created successfully!")


if __name__ == "__main__":
    create_tables()
