from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from iot_common.database.connection import SessionLocal
from iot_common.models import RoomMetric, ServerMetric


RETENTION_DAYS = 30


def cleanup_old_metrics():
    cutoff = datetime.now(timezone.utc) - timedelta(
        days=RETENTION_DAYS
    )

    with SessionLocal.begin() as session:

        room_result = session.execute(
            delete(RoomMetric).where(
                RoomMetric.timestamp < cutoff
            )
        )

        server_result = session.execute(
            delete(ServerMetric).where(
                ServerMetric.timestamp < cutoff
            )
        )

        room_deleted = room_result.rowcount
        server_deleted = server_result.rowcount

    print("Metrics cleanup completed")
    print(f"Retention period: {RETENTION_DAYS} days")
    print(f"Room metrics deleted: {room_deleted}")
    print(f"Server metrics deleted: {server_deleted}")

    return {
        "room_metrics_deleted": room_deleted,
        "server_metrics_deleted": server_deleted,
    }


if __name__ == "__main__":
    cleanup_old_metrics()
