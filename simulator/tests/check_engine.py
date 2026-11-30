from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from iot_common.database.connection import engine
from iot_common.models import Incident, Room, RoomMetric, Server, ServerMetric
from iot_simulator.engine import SimulationEngine


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def check_engine():
    now = datetime.now(timezone.utc)

    with engine.connect() as connection:
        outer = connection.begin()
        factory = sessionmaker(
            bind=connection,
            autoflush=False,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            with factory() as session:
                room = session.get(Room, 1)
                assert room is not None and room.incident_mode == "MANUAL"
                servers = list(
                    session.scalars(select(Server).order_by(Server.id))
                )
                assert len(servers) == 3
                assert all(
                    server.status == "ON" and server.deleted_at is None
                    for server in servers
                )
                assert count(session, RoomMetric) == 0
                assert count(session, ServerMetric) == 0
                assert count(session, Incident) == 0
                target_id = servers[0].id
                other_id = servers[1].id

            with patch("iot_simulator.engine.SessionLocal", factory):
                simulator = SimulationEngine()
                result = simulator.run_cycle(now)
                assert result.server_count == 3
                assert result.active_servers == 3
                assert not result.room_alert and result.server_alerts == 0

                with factory() as session:
                    assert count(session, RoomMetric) == 1
                    assert count(session, ServerMetric) == 3
                    assert all(
                        metric.timestamp == now
                        for metric in session.scalars(select(ServerMetric))
                    )
                    assert session.scalar(select(RoomMetric)).timestamp == now

                print("First cycle persistence checks passed")

                simulator = SimulationEngine()
                simulator.run_cycle(now + timedelta(seconds=10))

                with factory() as session:
                    rows = list(
                        session.scalars(
                            select(ServerMetric)
                            .where(ServerMetric.server_id == target_id)
                            .order_by(ServerMetric.timestamp)
                        )
                    )
                    assert len(rows) == 2
                    assert abs(rows[1].cpu_usage - rows[0].cpu_usage) <= 5.000001
                    assert abs(rows[1].ram_usage - rows[0].ram_usage) <= 3.000001
                    assert (
                        abs(rows[1].storage_usage - rows[0].storage_usage)
                        <= 0.100001
                    )

                print("Restart and progressive metrics checks passed")

                with factory.begin() as session:
                    session.add(
                        Incident(
                            type="CPU_OVERLOAD",
                            server_id=target_id,
                            origin="MANUAL",
                            status="ACTIVE",
                            created_at=now,
                            expires_at=now + timedelta(seconds=120),
                        )
                    )
                    session.get(Server, other_id).status = "OFF"

                result = simulator.run_cycle(now + timedelta(seconds=20))
                assert result.active_servers == 2 and result.server_alerts == 1

                with factory() as session:
                    rows = {
                        metric.server_id: metric
                        for metric in session.scalars(
                            select(ServerMetric).where(
                                ServerMetric.timestamp == result.timestamp
                            )
                        )
                    }
                    assert rows[target_id].cpu_usage >= 95
                    assert rows[target_id].alert
                    assert rows[other_id].cpu_usage == 0
                    assert not rows[other_id].alert

                print("CPU incident and voluntary shutdown checks passed")

                with factory.begin() as session:
                    session.add(
                        Incident(
                            type="POWER_FAILURE",
                            server_id=None,
                            origin="MANUAL",
                            status="ACTIVE",
                            created_at=now + timedelta(seconds=20),
                            expires_at=now + timedelta(seconds=140),
                        )
                    )

                result = simulator.run_cycle(now + timedelta(seconds=30))
                assert result.active_servers == 0 and result.room_alert

                with factory() as session:
                    assert not session.get(Room, 1).power_status
                    assert session.get(Server, target_id).status == "ON"
                    assert session.get(Server, other_id).status == "OFF"
                    row = session.scalar(
                        select(RoomMetric).where(
                            RoomMetric.timestamp == result.timestamp
                        )
                    )
                    assert row.power_consumption == 0

                print("Power failure checks passed")

                result = simulator.run_cycle(now + timedelta(seconds=140))
                assert result.resolved_incidents == 2
                assert result.active_servers == 2

                with factory() as session:
                    assert session.get(Room, 1).power_status
                    assert all(
                        incident.resolution_type == "AUTOMATIC"
                        for incident in session.scalars(select(Incident))
                    )
                    session.get(Server, other_id)

                print("Automatic recovery checks passed")

                with factory.begin() as session:
                    session.get(Server, other_id).deleted_at = (
                        now + timedelta(seconds=145)
                    )

                result = simulator.run_cycle(now + timedelta(seconds=150))
                assert result.server_count == 2

                with factory() as session:
                    assert count(session, RoomMetric) == 6
                    assert count(session, ServerMetric) == 17
                    before = (
                        count(session, RoomMetric),
                        count(session, ServerMetric),
                    )

                print("Deleted server exclusion checks passed")

                original = simulator._run_cycle

                def fail_after_write(session, timestamp):
                    original(session, timestamp)
                    raise RuntimeError("Forced rollback")

                with factory.begin() as session:
                    session.get(Room, 1).incident_mode = "RANDOM"

                schedule_before = simulator.scheduler.next_incident_at

                with patch.object(
                    simulator,
                    "_run_cycle",
                    side_effect=fail_after_write,
                ):
                    try:
                        simulator.run_cycle(now + timedelta(seconds=160))
                    except RuntimeError as exc:
                        assert str(exc) == "Forced rollback"
                    else:
                        raise AssertionError("Expected cycle failure")

                assert simulator.scheduler.next_incident_at == schedule_before

                with factory() as session:
                    assert before == (
                        count(session, RoomMetric),
                        count(session, ServerMetric),
                    )

                print("Atomic rollback and scheduler restoration checks passed")
        finally:
            outer.rollback()
            print("Test transaction rolled back")

    with Session(engine) as session:
        assert count(session, Room) == 1
        assert count(session, Server) == 3
        assert count(session, RoomMetric) == 0
        assert count(session, ServerMetric) == 0
        assert count(session, Incident) == 0
        assert session.get(Room, 1).incident_mode == "MANUAL"
        assert all(
            server.status == "ON" and server.deleted_at is None
            for server in session.scalars(select(Server))
        )

    print("All engine integration checks passed")


if __name__ == "__main__":
    check_engine()
