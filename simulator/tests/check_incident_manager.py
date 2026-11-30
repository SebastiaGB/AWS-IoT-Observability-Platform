from datetime import datetime, timedelta, timezone

from iot_common.database.connection import SessionLocal
from iot_common.models import Incident
from iot_common.incident_types import IncidentType

from iot_simulator.incident_manager import (
    get_active_incidents,
    resolve_expired_incidents,
    generate_random_incident,
    group_active_incidents,
    RandomIncidentScheduler,
)


def check_incident_manager():
    now = datetime.now(timezone.utc)

    with SessionLocal() as session:
        try:
            assert len(get_active_incidents(session)) == 0

            expired = Incident(
                type="CPU_OVERLOAD",
                server_id=1,
                origin="MANUAL",
                status="ACTIVE",
                created_at=now - timedelta(minutes=5),
                expires_at=now - timedelta(minutes=1),
            )

            session.add(expired)
            session.flush()

            assert len(get_active_incidents(session)) == 1
            print("Active incident checks passed")

            resolved = resolve_expired_incidents(session, now)
            assert resolved == 1
            assert expired.status == "RESOLVED"
            assert expired.resolved_at == now
            assert expired.resolution_type == "AUTOMATIC"
            print("Automatic recovery checks passed")

            for _ in range(5):
                incident = generate_random_incident(session, now)
                assert incident is not None
                assert incident.origin == "RANDOM"
                assert incident.status == "ACTIVE"

                duration = (
                    incident.expires_at - incident.created_at
                ).total_seconds()
                assert 120 <= duration <= 300

            print("Random incident generation checks passed")

            active = get_active_incidents(session)
            keys = {
                (incident.type, incident.server_id)
                for incident in active
            }
            assert len(keys) == len(active)
            print("Duplicate prevention checks passed")

            room_incidents, server_incidents = group_active_incidents(active)
            grouped_count = len(room_incidents) + sum(
                len(types)
                for types in server_incidents.values()
            )
            assert grouped_count == len(active)
            assert all(
                isinstance(value, IncidentType)
                for value in room_incidents
            )
            print("Incident grouping checks passed")

            scheduler = RandomIncidentScheduler()
            assert scheduler.tick(session, "MANUAL", now) is None
            assert scheduler.next_incident_at is None
            assert scheduler.tick(session, "RANDOM", now) is None

            scheduled_time = scheduler.next_incident_at
            assert scheduled_time is not None

            interval = (scheduled_time - now).total_seconds()
            assert 300 <= interval <= 600

            generated = scheduler.tick(
                session,
                "RANDOM",
                scheduled_time,
            )
            assert generated is not None
            print("Random scheduler checks passed")

            scheduler.tick(session, "MANUAL", scheduled_time)
            assert scheduler.next_incident_at is None
            print("Manual mode checks passed")

            print("\nAll incident manager checks passed")
        finally:
            session.rollback()
            print("Test transaction rolled back")


if __name__ == "__main__":
    check_incident_manager()
