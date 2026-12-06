import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

# Find the root directory of our project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load credentials from the .env file
load_dotenv(BASE_DIR / ".env")

# Retrieve database credentials
database = os.getenv("POSTGRES_DB")
username = os.getenv("POSTGRES_USER")
password = os.getenv("POSTGRES_PASSWORD")

if not all([database, username, password]):
    raise ValueError("Missing PostgreSQL settings in .env")

# Create the PostgreSQL connection URL
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=username,
    password=password,
    host="localhost",
    port=5434,
    database=database,
)

# Create the SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)