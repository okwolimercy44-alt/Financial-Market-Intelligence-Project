import os
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

import requests
from dotenv import load_dotenv

# Locate the main project directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Load environment variables from the project .env file
load_dotenv(BASE_DIR / ".env")

# Retrieve the FMP API key securely
FMP_API_KEY = os.getenv("FMP_API_KEY")

# FMP historical stock price API endpoint
API_URL = "https://financialmodelingprep.com/stable/historical-price-eod/full"


# Stock and historical date range
SYMBOL = "AAPL"
START_DATE = "2021-11-28"
END_DATE = "2026-11-28"

# Destination for raw historical market-price data
OUTPUT_DIR = BASE_DIR / "data" / "raw" / "market_prices"

def fetch_historical_prices(symbol):
    """Retrieve historical daily stock prices from FMP."""

    # Check that the FMP API key is available
    if not FMP_API_KEY:
        raise ValueError(
            "FMP_API_KEY was not found. Check your .env file."
        )

    # Define the parameters for our FMP request
    params = {
        "symbol": symbol,   
        "from": START_DATE,
        "to": END_DATE,
    }


    # Send the API key securely in the request header
    headers = {
        "apikey": FMP_API_KEY
    }


    
    # Send the request to the FMP API
    response = requests.get(
        API_URL,
        params=params,
        headers=headers,
        timeout=30,
    )

    # Check whether the API request was successful
    response.raise_for_status()



    # Convert the JSON response into Python data
    price_data = response.json()

     # Confirm that the response contains a list of records
    if not isinstance(price_data, list):
        raise ValueError("FMP returned an unexpected response format.")

    # Check whether any records were returned
    if not price_data:
        print("No historical price records were returned.")
        return

    # Preview the first 10 records before validation
    print("\nFirst 10 market price records:")
    for record in price_data[:10]:
        print(record)

    
    # Define the fields required for our market-price data
    required_fields = {
        "symbol",
        "date",
        "open",
        "high",
        "low",
        "close",
        "volume",
    }

    # Check every record for missing fields
    for record in price_data:
        missing_fields = required_fields - record.keys()

        if missing_fields:
            raise ValueError(
                f"Record is missing required fields: {missing_fields}"
            )

    # Create the output directory if it does not exist
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate a timestamp for this data retrieval
    retrieval_time = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


    # Create a unique filename for the retrieved data
    file_name = f"{symbol}_{START_DATE}_{END_DATE}_{retrieval_time}.json"



    # Combine the destination folder and filename
    output_file = OUTPUT_DIR / file_name


    # Save the retrieved market data as a JSON file
    output_file.write_text(
        json.dumps(price_data, indent=4),
        encoding="utf-8"
    )


    # Display a summary of the ingestion
    print("\nData retrieval successful!")
    print(f"Stock: {symbol}")
    print(f"Records retrieved: {len(price_data)}")
    print(f"Raw data saved to: {output_file}")


    return price_data

def display_summary(results):
    print("\n" + "=" * 65)
    print("FINANCIAL MARKET INTELLIGENCE - INGESTION SUMMARY")
    print("=" * 65)

    print(f"{'STOCK':<12}{'RECORDS RETRIEVED':<22}{'STATUS':<15}")
    print("-" * 65)

    for result in results:
        print(
            f"{result['symbol']:<12}"
            f"{result['records']:<22}"
            f"{result['status']:<15}"
        )

    print("=" * 65)


if __name__ == "__main__":

    # Define the stocks we want to retrieve
    STOCK_SYMBOLS = ["AAPL", "MSFT", "AMZN", "NVDA", "TSLA"]


    results = []

    # Retrieve historical prices for each stock
    for symbol in STOCK_SYMBOLS:
        try:
            price_data = fetch_historical_prices(symbol)

            results.append({
                "symbol": symbol,
                "records": len(price_data),
                "status": "SUCCESS"
})
        except Exception as error:
            print(f"Failed to retrieve {symbol}: {error}")

    display_summary(results)


            