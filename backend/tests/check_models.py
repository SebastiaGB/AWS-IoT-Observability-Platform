from sqlalchemy.orm import configure_mappers

from iot_common.database.base import Base
import iot_common.models


def check_models():
    configure_mappers()

    expected_tables = {
        "room",
        "servers",
        "room_metrics",
        "server_metrics",
        "incidents",
    }

    registered_tables = set(Base.metadata.tables)

    assert registered_tables == expected_tables

    for table in Base.metadata.sorted_tables:
        print(
            f"Table: {table.name} | "
            f"Columns: {len(table.columns)}"
        )

    print("All models registered successfully")


if __name__ == "__main__":
    check_models()
