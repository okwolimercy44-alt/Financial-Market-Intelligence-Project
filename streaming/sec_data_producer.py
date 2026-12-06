import json
from pathlib import Path

from kafka import KafkaProducer


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SEC_DATA_DIR = PROJECT_ROOT / "data" / "raw" / "sec_filings"

KAFKA_SERVER = "localhost:9092"

FILINGS_TOPIC = "sec-filings"
FACTS_TOPIC = "financial-facts"


# Company identifiers
COMPANIES = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "AMZN": "0001018724",
    "NVDA": "0001045810",
    "TSLA": "0001318605",
}

def create_producer():
    """Connect Python to the Kafka broker."""

    return KafkaProducer(
        bootstrap_servers=KAFKA_SERVER,
        acks="all",
        retries=5
    )


def load_filing_records():
    """Load relevant SEC filing records for all companies."""

    filing_records = []

    relevant_forms = {"10-K", "10-Q", "8-K"}

    for symbol, cik in COMPANIES.items():

        file_path = SEC_DATA_DIR / f"{symbol}_submissions.json"

        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        recent_filings = data["filings"]["recent"]

        for index, form in enumerate(recent_filings["form"]):

            if form not in relevant_forms:
                continue

            record = {
                "symbol": symbol,
                "cik": cik,
                "accession_number": recent_filings["accessionNumber"][index],
                "form": form,
                "filing_date": recent_filings["filingDate"][index],
                "report_date": recent_filings["reportDate"][index],
                "acceptance_datetime": recent_filings["acceptanceDateTime"][index],
                "primary_document": recent_filings["primaryDocument"][index]
            }

            filing_records.append(record)

    return filing_records


def load_financial_facts():
    """Extract selected financial observations from SEC Company Facts."""

    financial_records = []

    selected_concepts = [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "NetIncomeLoss",
        "Assets",
        "Liabilities",
        "StockholdersEquity",
        "OperatingIncomeLoss",
        "CashAndCashEquivalentsAtCarryingValue",
        "EarningsPerShareBasic"
    ]

    for symbol, cik in COMPANIES.items():

        file_path = SEC_DATA_DIR / f"{symbol}_company_facts.json"

        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        concepts = data.get("facts", {}).get("us-gaap", {})

        for concept in selected_concepts:

            if concept not in concepts:
                continue

            concept_data = concepts[concept]

            for unit, observations in concept_data["units"].items():

                for observation in observations:

                    record = {
                        "symbol": symbol,
                        "cik": cik,
                        "concept": concept,
                        "label": concept_data.get("label"),
                        "unit": unit,
                        "value": observation.get("val"),
                        "start_date": observation.get("start"),
                        "period_end": observation.get("end"),
                        "form": observation.get("form"),
                        "filed": observation.get("filed"),
                        "accession_number": observation.get("accn"),
                        "fiscal_year": observation.get("fy"),
                        "fiscal_period": observation.get("fp"),
                        "frame": observation.get("frame")
                    }

                    financial_records.append(record)

    return financial_records



def publish_records(producer, topic, records):
    """Publish records to a Kafka topic and confirm delivery."""

    futures = []

    for record in records:
        message = json.dumps(record).encode("utf-8")
        key = record["symbol"].encode("utf-8")

        future = producer.send(
            topic,
            key=key,
            value=message
        )

        futures.append(future)

    for future in futures:
        future.get(timeout=30)

    print(f"Successfully published {len(records)} records to {topic}.")


def publish_sec_data():
    """Publish SEC filings and financial facts to Kafka."""

    producer = create_producer()

    try:
        print("Loading SEC filing records...")
        filings = load_filing_records()

        print("Loading SEC financial facts...")
        facts = load_financial_facts()

        print(f"Filing records prepared: {len(filings)}")
        print(f"Financial facts prepared: {len(facts)}")

        publish_records(producer, FILINGS_TOPIC, filings)
        publish_records(producer, FACTS_TOPIC, facts)

    finally:
        producer.close()


if __name__ == "__main__":
    publish_sec_data()
