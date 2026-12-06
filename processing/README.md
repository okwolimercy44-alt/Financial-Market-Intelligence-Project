# Processing Layer – Python

## Overview

The processing layer is responsible for consuming financial market events from Apache Kafka, transforming the incoming records into a structured format, and preparing them for storage in PostgreSQL.

This project implements the processing layer using Python and the `kafka-python` and SQLAlchemy libraries.

## Architecture

`Apache Kafka → Python Consumer → Data Transformation → PostgreSQL`

## Technology Used

- **Python:** Reads and transforms market data records.
- **kafka-python:** Connects Python to the Kafka broker and consumes messages.
- **SQLAlchemy:** Executes database operations.
- **PostgreSQL:** Stores the processed market data.

## Processing Implementation

The consumer is implemented in:

`database/load_market_prices.py`

Its responsibilities include:

1. Connecting to the Kafka broker at `localhost:9092`.
2. Subscribing to the `market-prices` topic.
3. Reading available Kafka messages.
4. Deserialising JSON messages into Python objects.
5. Mapping incoming fields to the PostgreSQL table structure.
6. Inserting transformed records into the `market_prices` table.
7. Committing Kafka offsets after successful database insertion.

## Data Transformation

The incoming Kafka records use fields such as:

| Kafka field | PostgreSQL field |
|---|---|
| symbol | symbol |
| date | date |
| open | open |
| high | high |
| low | low |
| close | close |
| volume | volume |
| change | price_change |
| changePercent | change_percent |
| vwap | vwap |

The transformation ensures that incoming records match the PostgreSQL table structure.

## Duplicate Handling

The database table uses a composite primary key consisting of `symbol` and `date`.

The SQL insertion statement uses:

```sql
ON CONFLICT (symbol, date) DO NOTHING;
```

This prevents duplicate market records from being inserted.

## Implementation Verification

The Python consumer successfully processed **6,275 Kafka records** and stored them in PostgreSQL.

The resulting records were verified using a SQL query that retrieved:

- Stock symbols
- Trading dates
- Closing prices
- Trading volumes

## Running the Processing Script

From the project root directory, execute:

```powershell
python -m database.load_market_prices
```

To verify the stored records:

```powershell
python -m database.verify_market_prices
```

## Processing Approach

Python was selected for the implemented processing layer instead of Apache Spark Structured Streaming.

The current implementation consumes available Kafka messages in a batch-style process. It does not implement continuous stream processing.

Spark Structured Streaming was explored but was not included in the final implementation.

## Future Improvements

- Add stronger data validation.
- Improve error handling and logging.
- Introduce continuous message consumption.
- Add automated processing orchestration.
- Evaluate Apache Spark for larger-scale distributed processing.