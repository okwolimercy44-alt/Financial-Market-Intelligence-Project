
from pathlib import Path
from sqlalchemy import text
from config.settings import engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ANALYTICS_DIR = PROJECT_ROOT / "analytics"

queries = [
    ("LATEST STOCK PRICES", "latest_prices.sql"),
    ("DAILY PRICE CHANGES", "daily_price_changes.sql"),
    ("TRADING VOLUME ANALYSIS", "volume_analysis.sql"),
    ("PRICE EXTREMES", "price_extremes.sql"),
]

with engine.connect() as connection:
    for title, filename in queries:
        query = (ANALYTICS_DIR / filename).read_text(encoding="utf-8")

        print(f"\n{title}")
        print("-" * 65)

        results = connection.execute(text(query))

        for row in results:
            print(row)
