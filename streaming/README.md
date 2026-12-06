# Layer 3: Event Streaming with Apache Kafka

## 1. Overview

This layer uses Apache Kafka to receive, store, and distribute financial data events produced by the Python ingestion pipeline.

The project uses three Kafka topics:

- `market-prices`
- `sec-filings`
- `financial-facts`

The current implementation replays previously collected historical data into Kafka. It is a batch publication of historical records, not a live stock-exchange feed.

## 2. Architecture

```text
FMP Market Data ──> Python Producer ──> market-prices

SEC Submissions ──> Python Producer ──> sec-filings

SEC Company Facts ─> Python Producer ──> financial-facts

                    Apache Kafka
                         |
                         v
             Spark Structured Streaming
                         |
                         v
                    PostgreSQL
                         |
                         v
                Power BI / Looker
```

## 3. Kafka Environment

Kafka runs locally in Docker.

| Setting | Configuration |
|---|---|
| Docker container | financial-market-kafka |
| Kafka image | apache/kafka:4.1.1 |
| Broker address | localhost:9092 |
| Number of partitions per topic | 3 |
| Replication factor | 1 |
| Deployment | Single-broker local environment |

The replication factor of 1 is suitable for local development but does not provide production-level broker redundancy.

### Start Kafka

```powershell
docker compose -f docker-compose.kafka.yml up -d
```

### Verify the broker

```powershell
docker exec financial-market-kafka /opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server localhost:9092
```

### List topics

```powershell
docker exec financial-market-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

## 4. Python Producers

### Market Price Producer

File: `market_price_producer.py`

Responsibilities:

- Reads historical FMP JSON snapshots.
- Combines records from multiple snapshots.
- Removes overlapping records using `symbol` and `date` as the deduplication key.
- Serializes records into JSON.
- Publishes events to `market-prices`.

Result: 6,275 unique market-price records published.

### SEC Data Producer

File: `sec_data_producer.py`

Responsibilities:

- Reads SEC submissions metadata.
- Extracts relevant 10-K, 10-Q, and 8-K filing records.
- Reads SEC Company Facts JSON files.
- Extracts selected financial concepts and observations.
- Preserves company identifiers, units, dates, accession numbers, and filing provenance.
- Publishes filing metadata to `sec-filings`.
- Publishes financial observations to `financial-facts`.

Results:

- 567 filing records published.
- 9,041 financial observations published.

## 5. Kafka Topic Results

All three topics were verified using Kafka's partition offset command.

| Topic | Partition 0 | Partition 1 | Partition 2 | Total |
|---|---:|---:|---:|---:|
| market-prices | 2,113 | 2,064 | 2,098 | 6,275 |
| sec-filings | 232 | 0 | 335 | 567 |
| financial-facts | 3,742 | 0 | 5,299 | 9,041 |
| **Total** | **6,087** | **2,064** | **7,732** | **15,883** |

The empty partition in the SEC topics is expected in this setup. Records are keyed by company symbol, and the five company keys were assigned to partitions 0 and 2.

### Verify topic offsets

```powershell
docker exec financial-market-kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic market-prices

docker exec financial-market-kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic sec-filings

docker exec financial-market-kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic financial-facts
```

### Inspect sample market events

```powershell
docker exec financial-market-kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic market-prices --from-beginning --max-messages 5
```

## 6. Data Handling Decisions

### Market prices

Multiple raw snapshots can contain overlapping historical records. The producer deduplicates these records by company symbol and trading date before publishing.

### SEC filing metadata

Only 10-K, 10-Q, and 8-K submissions are included in the filing topic.

The SEC Submissions API provides filing metadata. Full filing documents and their narrative content have not been downloaded.

### SEC financial facts

The producer extracts selected financial concepts from Company Facts.

Observations preserve:

- Company symbol and CIK
- Financial concept and label
- Unit and reported value
- Start date and reporting-period end date
- Filing form and filing date
- Accession number
- Fiscal year and fiscal period
- SEC reporting frame, where available

Duration-based facts may have both start and end dates. Instant facts may have only an end date.

Some quarterly observations may represent year-to-date totals rather than standalone quarters. Repeated observations and amended filings may also exist. These distinctions must be handled during downstream processing.

### Historical analysis window

The intended common analytical window is approximately November 28, 2021 to November 28, 2026.

The complete SEC history is retained in raw storage and Kafka. Filtering and period alignment will happen downstream in Spark.

Filing dates and financial reporting-period end dates are different fields and must not be treated as interchangeable.

## 7. Important Limitations

- Historical market data is replayed in batches; this is not a real-time exchange feed.
- Kafka currently runs as a single local broker.
- SEC filing metadata is available, but full filing documents have not been ingested.
- The project does not currently ingest a dedicated financial news feed.
- Financial observations require careful period alignment and validation before analysis.

## 8. Dependencies

The Python Kafka client is recorded in the root `requirements.txt`:

```text
kafka-python==3.0.13
```

## 9. Next Layer

**Layer 4: Processing with Apache Spark Structured Streaming**

Spark will consume events from the three Kafka topics, parse JSON records, validate and transform the data, and prepare structured outputs for PostgreSQL.