
import json
from pathlib import Path

from kafka import KafkaProducer

# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw" / "market_prices"

KAFKA_SERVER = "localhost:9092"
KAFKA_TOPIC = "market-prices"


def create_producer():
    """Connect Python to the Kafka broker."""

    return KafkaProducer(
        bootstrap_servers=KAFKA_SERVER,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        acks="all",
        retries=5
    )


def load_market_records():
    """Read market-price JSON files and remove duplicate stock-date records."""

    unique_records = {}

    json_files = sorted(RAW_DATA_DIR.glob("*.json"))

    for file_path in json_files:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            data = [data]

        for record in data:
            key = (record["symbol"], record["date"])
            unique_records[key] = record

    return list(unique_records.values())


def publish_market_records():
    """Publish unique market records to Kafka."""

    records = load_market_records()

    print(f"Unique records loaded: {len(records)}")

    producer = create_producer()

    try:
        for record in records:
            producer.send(KAFKA_TOPIC, value=record)

        producer.flush()

        print(f"Successfully published {len(records)} records to Kafka.")

    finally:
        producer.close()


if __name__ == "__main__":
    publish_market_records()
