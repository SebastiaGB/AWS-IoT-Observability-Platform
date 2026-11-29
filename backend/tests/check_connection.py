from sqlalchemy import text

from iot_common.database.connection import engine


def check_connection():
    with engine.connect() as connection:
        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        version = connection.execute(
            text("SELECT version()")
        ).scalar_one()

        print("Database connection successful")
        print(f"Database: {database}")
        print(f"Version: {version}")


if __name__ == "__main__":
    check_connection()
