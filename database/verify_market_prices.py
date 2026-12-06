from sqlalchemy import text
from config.settings import engine

def verify_market_prices():
    query = text("""
        SELECT symbol, date, close, volume
        FROM market_prices
        ORDER BY date DESC
        LIMIT 5;
    """)

    with engine.connect() as connection:
        results = connection.execute(query)

        print("\nLatest market price records:")
        for row in results:
            print(row)

if __name__ == "__main__":
    verify_market_prices()