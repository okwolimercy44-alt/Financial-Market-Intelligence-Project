from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config.settings import engine


def test_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar_one()

            print("Database connection successful!")
            print(f"PostgreSQL response: {result}")

    except SQLAlchemyError as error:
        print("Database connection failed.")
        print(error)


if __name__ == "__main__":
    test_connection()