from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from iot_common.database.connection import SessionLocal
from iot_common.models import RoomMetric, ServerMetric


RETENTION_DAYS = 30


def cleanup_old_metrics():
    cutoff = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
    with SessionLocal.begin() as session:
        room_result = session.execute(
            delete(RoomMetric).where(RoomMetric.timestamp < cutoff)
        )
        server_result = session.execute(
            delete(ServerMetric).where(ServerMetric.timestamp < cutoff)
        )
        result = {
            "room_metrics_deleted": room_result.rowcount,
            "server_metrics_deleted": server_result.rowcount,
        }
    return result


if __name__ == "__main__":
    result = cleanup_old_metrics()
    print("Metrics cleanup completed")
    print(f"Retention period: {RETENTION_DAYS} days")
    print(f"Room metrics deleted: {result['room_metrics_deleted']}")
    print(f"Server metrics deleted: {result['server_metrics_deleted']}")
