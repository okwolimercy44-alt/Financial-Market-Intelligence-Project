# Financial Data Ingestion

## 1. Overview

The ingestion layer is responsible for retrieving financial data from external sources and preserving the original responses for downstream processing.

It is the entry point of the Financial Market Intelligence Platform's data pipeline.

The project currently uses two primary data sources:

1. **Financial Modeling Prep (FMP):** Historical daily stock market data.
2. **SEC EDGAR:** Company filing submissions and structured financial facts.

Python is used to communicate with these external APIs, retrieve the responses, handle HTTP errors and save the raw data in JSON format.

The retrieved data will subsequently be processed, validated, streamed and stored in PostgreSQL.

---

## 2. Data Sources

### 2.1 Financial Modeling Prep (FMP)

FMP provides historical daily stock market data for the companies selected for this project.

The ingestion script retrieves historical price information for five US-listed companies:

| Symbol | Company |
|---|---|
| AAPL | Apple Inc. |
| MSFT | Microsoft Corporation |
| AMZN | Amazon.com, Inc. |
| NVDA | NVIDIA Corporation |
| TSLA | Tesla, Inc. |

The historical data covers the intended five-year period, subject to the provider's available data and endpoint restrictions.

**Fields retrieved:**

- `symbol`: Stock ticker.
- `date`: Trading date.
- `open`: Opening price.
- `high`: Highest price during the trading period.
- `low`: Lowest price during the trading period.
- `close`: Closing price.
- `volume`: Number of shares traded.
- `change`: Price change.
- `changePercent`: Percentage price change.
- `vwap`: Volume-weighted average price.

**Why FMP was selected**

FMP provides a structured API for retrieving historical market information. This allows the project to collect comparable price and trading data across multiple companies.

### 2.2 SEC EDGAR

SEC EDGAR is the US Securities and Exchange Commission's electronic filing and company-data system.

It provides access to company filing information and structured financial facts.

Unlike FMP, which supplies market trading information, SEC EDGAR provides regulatory filing information and reported company financial data.

The project retrieves information for the same five companies.

Two SEC endpoints are used:

**A. Submissions API**

Endpoint pattern:

`https://data.sec.gov/submissions/CIK{CIK}.json`

This endpoint provides company filing history and submission metadata.

Information includes filing types, filing dates, accession numbers and reporting periods where available.

The retrieved metadata helps identify filings such as:

- Form 10-K: Annual reports.
- Form 10-Q: Quarterly reports.
- Form 8-K: Current reports and significant company disclosures.

**B. Company Facts API**

Endpoint pattern:

`https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json`

This endpoint provides structured financial facts reported by companies through XBRL.

The data includes financial concepts such as revenue, assets, liabilities, cash flows and other reported financial measures, depending on company reporting.

The response contains different namespaces, including:

- `dei`: Document and entity information.
- `us-gaap`: Standardised US Generally Accepted Accounting Principles concepts.

**Why SEC EDGAR was selected**

SEC EDGAR provides regulatory and financial reporting information that complements the market-price data retrieved from FMP.

Combining these sources will allow the platform to compare market activity with reported company financial performance.

---

## 3. Company Identifiers

SEC EDGAR identifies companies using a Central Index Key (CIK), rather than stock ticker symbols.

The project maintains a mapping between each stock symbol and its corresponding SEC CIK.

| Symbol | SEC CIK |
|---|---|
| AAPL | 0000320193 |
| MSFT | 0000789019 |
| AMZN | 0001018724 |
| NVDA | 0001045810 |
| TSLA | 0001318605 |

These identifiers are used to construct the SEC API request URLs.

---

## 4. Project Structure

The ingestion-related directory structure is organised as follows:

```text
financial-market-intelligence-platform/
│
├── ingestion/
│   ├── market_data/
│   │   └── fetch_prices.py
│   │
│   ├── sec_data/
│   │   └── fetch_sec_data.py
│   │
│   ├── news_data/
│   │   └── fetch_news.py
│   │
│   └── README.md
│
├── data/
│   └── raw/
│       ├── market_prices/
│       ├── sec_filings/
│       ├── financial_facts/
│       └── news/
│
├── config/
├── database/
├── processing/
├── streaming/
├── orchestration/
├── data_quality/
├── dashboards/
├── scripts/
└── tests/
```

The two active ingestion scripts are:

- `fetch_prices.py`
- `fetch_sec_data.py`

The `news_data` directory is currently a placeholder. A separate news ingestion source has not been implemented.

---

## 5. FMP Market Data Ingestion

### Script

`ingestion/market_data/fetch_prices.py`

### Purpose

This script connects to the FMP API, retrieves historical daily price records for the five selected companies and saves the responses as JSON files.

### API authentication

The FMP API key is stored in the project's `.env` file.

The key is loaded through the project's environment configuration rather than being hardcoded into the Python script.

The `.env` file is excluded from Git through `.gitignore` to prevent credentials from being committed to the repository.

### Ingestion process

The script follows this general workflow:

1. Load the API configuration.
2. Identify the five stock symbols.
3. Construct the historical price API request.
4. Send the request to FMP.
5. Retrieve the response.
6. Process the returned JSON data.
7. Save the raw response in `data/raw/market_prices/`.
8. Display a summary of the retrieval results.

### Output format

The retrieved responses are saved as timestamped JSON files.

Example filename:

`AAPL_2021-11-28_2026-11-28_20261130T004541Z.json`

Timestamped filenames preserve individual ingestion snapshots rather than overwriting earlier responses.

### Execution command

Run from the project root:

```powershell
python ingestion/market_data/fetch_prices.py
```

### Verified results

The ingestion script successfully retrieved 1,255 records for each of the five companies.

| Symbol | Records retrieved | Status |
|---|---:|---|
| AAPL | 1,255 | Successful |
| MSFT | 1,255 | Successful |
| AMZN | 1,255 | Successful |
| NVDA | 1,255 | Successful |
| TSLA | 1,255 | Successful |
| **Total** | **6,275** | **Successful** |

These are stock-date records, not necessarily 6,275 different trading dates.

The script also displays a console summary showing the retrieval status for each company.

---

## 6. SEC EDGAR Ingestion

### Script

`ingestion/sec_data/fetch_sec_data.py`

### Purpose

This script retrieves filing submission metadata and structured company financial facts from SEC EDGAR for all five selected companies.

### API identification

SEC requests include a descriptive User-Agent header identifying the application and providing a contact email address.

This follows the SEC's requirement for identifiable automated requests.

No API key is required for the public SEC submissions and Company Facts endpoints used in this project.

### Ingestion process

For each company, the script:

1. Retrieves its SEC CIK.
2. Constructs the Submissions API URL.
3. Retrieves the filing history.
4. Constructs the Company Facts API URL.
5. Retrieves the structured financial facts.
6. Creates the destination directory if necessary.
7. Saves the submissions response as JSON.
8. Saves the Company Facts response as JSON.
9. Prints a success message for the company.

The script includes a timeout for HTTP requests and checks the response status before converting the response to JSON.

It also uses exception handling so that an error for one company does not prevent the remaining companies from being attempted.

### Output files

Each company produces two files.

| Company | Submissions file | Company Facts file |
|---|---|---|
| AAPL | AAPL_submissions.json | AAPL_company_facts.json |
| MSFT | MSFT_submissions.json | MSFT_company_facts.json |
| AMZN | AMZN_submissions.json | AMZN_company_facts.json |
| NVDA | NVDA_submissions.json | NVDA_company_facts.json |
| TSLA | TSLA_submissions.json | TSLA_company_facts.json |

All ten files are saved in:

`data/raw/sec_filings/`

### Execution command

Run from the project root:

```powershell
python ingestion/sec_data/fetch_sec_data.py
```

### Verified results

The script successfully retrieved both SEC datasets for all five companies.

| Symbol | Submissions | Company Facts | Status |
|---|---|---|---|
| AAPL | Retrieved | Retrieved | Successful |
| MSFT | Retrieved | Retrieved | Successful |
| AMZN | Retrieved | Retrieved | Successful |
| NVDA | Retrieved | Retrieved | Successful |
| TSLA | Retrieved | Retrieved | Successful |

**Total SEC output: 10 JSON files.**

---

## 7. Understanding the SEC Company Facts Structure

The Company Facts response contains a large collection of financial concepts and observations.

Each concept can contain:

- `label`: Human-readable name of the financial concept.
- `description`: Explanation of the concept.
- `units`: Measurement units, such as USD or shares.
- `val`: Reported numerical value.
- `start`: Beginning of the reporting period, when applicable.
- `end`: End date or measurement date.
- `form`: Filing type.
- `fy`: Fiscal year.
- `fp`: Fiscal period.
- `filed`: Date the information was filed with the SEC.
- `accn`: Filing accession number.
- `frame`: Optional standardized reporting-period identifier.

### Duration-based facts

Some financial metrics describe activity over a period.

For example, revenue is generally reported over a quarter or financial year.

These observations commonly contain both `start` and `end`.

### Instant facts

Other metrics describe a company's position at a particular date.

For example, shares outstanding and many balance-sheet values are measured at a specific point in time.

These observations may contain an `end` date without a `start` date.

### Important processing consideration

Quarterly SEC facts can represent cumulative year-to-date values rather than standalone quarterly values.

Therefore, quarterly financial analysis must distinguish between individual-quarter observations and cumulative reporting periods.

The processing layer must also consider reporting dates, filing dates, units, amendments and repeated observations.

The raw Company Facts responses are preserved so that these decisions can be made during downstream processing without losing the original source information.

---

## 8. Raw Data Storage

The ingestion layer currently saves API responses as JSON files.

This is intentional.

Raw storage preserves the original information retrieved from the external providers before transformations or business rules are applied.

The raw data directories are:

| Directory | Purpose |
|---|---|
| `data/raw/market_prices/` | FMP historical market-price responses |
| `data/raw/sec_filings/` | SEC submissions and Company Facts responses |
| `data/raw/financial_facts/` | Reserved for future processed or organised financial-fact outputs |
| `data/raw/news/` | Reserved for future news-related data |

The raw data directories are excluded from Git to avoid committing large datasets to the source-code repository.

The `.env` file is also excluded because it contains sensitive configuration values.

---

## 9. Ingestion Validation and Results

The following results have been verified during development:

| Validation | Result |
|---|---|
| FMP API retrieval | Successful |
| Five stock symbols retrieved | Successful |
| 1,255 records per stock | Verified |
| 6,275 total stock-date records | Verified |
| SEC Submissions API retrieval | Successful |
| SEC Company Facts API retrieval | Successful |
| Five SEC companies retrieved | Successful |
| Ten SEC JSON files saved | Verified |
| Raw output directories populated | Verified |
| PostgreSQL connection test | Successful |

The PostgreSQL connection has been tested separately.

However, the raw JSON files have not yet been loaded into PostgreSQL. That belongs to the subsequent storage and data-loading work.

---

## 10. Re-running the Ingestion Scripts

Activate the project's virtual environment before running the scripts.

In PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Run FMP market data ingestion:

```powershell
python ingestion/market_data/fetch_prices.py
```

Run SEC EDGAR ingestion:

```powershell
python ingestion/sec_data/fetch_sec_data.py
```

Both scripts should be executed from the project root so that the project's configuration and file paths resolve correctly.

The FMP script creates timestamped snapshots, while the SEC script saves company-specific files.

---




## 12. Ingestion Layer Completion Summary

The initial ingestion implementation establishes the connection between the Financial Market Intelligence Platform and its two selected external data sources.

**Completed:**

- Python-based FMP API integration.
- Historical market-price retrieval for five companies.
- Python-based SEC EDGAR integration.
- SEC submissions metadata retrieval.
- SEC Company Facts retrieval.
- Raw JSON file storage.
- Environment-based API credential management.
- HTTP response checking and timeout handling.
- Per-company exception handling in SEC ingestion.
- Console-based retrieval summaries for market data.
- Successful verification of retrieved output files.

**Next stage:**

The next stage of development will focus on the platform's event-streaming layer using Apache Kafka.

The raw data collected here will provide the foundation for subsequent processing, storage, quality checks and dashboard development.

---

**Project:** Financial Market Intelligence Platform  
**Layer:** Data Sources and Ingestion  
**Primary language:** Python  
**Data format:** JSON  
**External sources:** Financial Modeling Prep and SEC EDGAR