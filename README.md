\# Financial Market Intelligence Platform



\## Project Overview



The Financial Market Intelligence Platform is an end-to-end data engineering and analytics project designed to collect, ingest, process, store, validate, and visualize financial market data from multiple external sources.



The platform focuses on US-listed equities across the NYSE and NASDAQ exchanges.



\## Project Objectives



\- Integrate financial market and financial news APIs.

\- Build automated data ingestion pipelines.

\- Implement event streaming using Apache Kafka.

\- Process and transform financial data using Apache Spark.

\- Store structured financial datasets in PostgreSQL.

\- Implement data quality validation.

\- Orchestrate workflows using Apache Airflow.

\- Develop analytical dashboards using Power BI.



\## Initial Market Coverage



AAPL, MSFT, NVDA, AMZN, GOOGL, JPM, GS, V, KO, TSLA.



\## Technology Stack



\- Python

\- Apache Kafka

\- Apache Spark

\- PostgreSQL

\- Apache Airflow

\- Great Expectations

\- SQL

\- Docker

\- Power BI

\- Git and GitHub



\## Project Status



Day 1 – Infrastructure and data ingestion: In progress.

\#\# Dashboard

![Dashboard](docs/dashboard.png)

The dashboard is a Streamlit web app in the `dashboard/` folder. It reads the `market_prices` table in PostgreSQL (read-only) and shows a market overview, latest prices, price and volume charts, market trends and individual stock performance.

The financial news panel shows "not connected yet" until a news pipeline and news table exist.

To run it, start the database container, then from the project root run:

```
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Then open http://localhost:8501 in your browser.

