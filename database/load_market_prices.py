
import json

from kafka import KafkaConsumer
from sqlalchemy import text

from config.settings import engine


KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "market-prices"


def load_market_prices():

    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_SERVER,
        group_id="market-prices-postgres-loader",
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=10000,
        value_deserializer=lambda value: json.loads(value.decode("utf-8"))
    )

    records = []

    try:
        print("Reading market records from Kafka...")

        for message in consumer:
            record = message.value

            records.append({
                "symbol": record["symbol"],
                "date": record["date"],
                "open": record["open"],
                "high": record["high"],
                "low": record["low"],
                "close": record["close"],
                "volume": record["volume"],
                "price_change": record["change"],
                "change_percent": record["changePercent"],
                "vwap": record["vwap"]
            })

        if records:
            insert_query = text("""
                INSERT INTO market_prices (
                    symbol, date, open, high, low, close,
                    volume, price_change, change_percent, vwap
                )
                VALUES (
                    :symbol, :date, :open, :high, :low, :close,
                    :volume, :price_change, :change_percent, :vwap
                )
                ON CONFLICT (symbol, date) DO NOTHING;
            """)

            with engine.begin() as connection:
                connection.execute(insert_query, records)

            consumer.commit()

            print(f"Successfully processed {len(records)} Kafka records.")

        else:
            print("No new market records found in Kafka.")

    finally:
        consumer.close()

    with engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM market_prices")
        ).scalar_one()

    print(f"Total records in PostgreSQL: {count}")


if __name__ == "__main__":
    load_market_prices()
