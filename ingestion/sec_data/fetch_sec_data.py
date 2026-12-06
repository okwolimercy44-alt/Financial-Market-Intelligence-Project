import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# Locate the main project directory
BASE_DIR = Path(__file__).resolve().parents[2]


# Destination folder for raw SEC data
OUTPUT_DIR = BASE_DIR / "data" / "raw" / "sec_filings"

# Stock symbols and their SEC Central Index Key (CIK)
COMPANIES = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "AMZN": "0001018724",
    "NVDA": "0001045810",
    "TSLA": "0001318605",
}

# Load settings (such as the SEC contact email) from the .env file
load_dotenv(BASE_DIR / ".env")

SEC_CONTACT_EMAIL = os.getenv("SEC_CONTACT_EMAIL")

if not SEC_CONTACT_EMAIL:
    raise ValueError("Missing SEC_CONTACT_EMAIL in .env")

# Identify our application to the SEC
HEADERS = {
    "User-Agent": f"FinancialMarketIntelligencePlatform contact: {SEC_CONTACT_EMAIL}"
}

# SEC EDGAR API endpoints
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{}.json"

COMPANY_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{}.json"


def fetch_sec_json(url):
    """Retrieve JSON data from an SEC EDGAR endpoint."""

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    # Check whether the request was successful
    response.raise_for_status()

    # Convert the response into Python data
    return response.json()


def fetch_company_data(symbol, cik):
    """Retrieve SEC submissions and company facts for one company."""

    # Build the SEC API URLs using the company's CIK
    submissions_url = SUBMISSIONS_URL.format(cik)
    company_facts_url = COMPANY_FACTS_URL.format(cik)

    # Retrieve the company's filing history
    submissions_data = fetch_sec_json(submissions_url)

    # Pause briefly before the next SEC request
    time.sleep(0.2)

    # Retrieve the company's structured financial facts
    company_facts_data = fetch_sec_json(company_facts_url)

        # Create the output directory if it does not exist
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save the company's filing history
    submissions_file = OUTPUT_DIR / f"{symbol}_submissions.json"

    submissions_file.write_text(
        json.dumps(submissions_data, indent=4),
        encoding="utf-8"
    )

    # Save the company's financial facts
    facts_file = OUTPUT_DIR / f"{symbol}_company_facts.json"

    facts_file.write_text(
        json.dumps(company_facts_data, indent=4),
        encoding="utf-8"
    )

    print(f"Successfully retrieved SEC data for {symbol}")
    print(f"  Submissions saved: {submissions_file.name}")
    print(f"  Company facts saved: {facts_file.name}")


if __name__ == "__main__":

    # Retrieve SEC data for all five companies
    for symbol, cik in COMPANIES.items():

        try:
            fetch_company_data(symbol, cik)

        except Exception as error:
            print(f"Failed to retrieve {symbol}: {error}")


