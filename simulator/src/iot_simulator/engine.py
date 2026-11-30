from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from iot_common.database.connection import SessionLocal
from iot_common.models import Room, Server, RoomMetric, ServerMetric
from iot_simulator.alerts import evaluate_room_alert, evaluate_server_alert
from iot_simulator.incident_manager import (
    RandomIncidentScheduler,
    get_active_incidents,
    group_active_incidents,
    resolve_expired_incidents,
)
from iot_simulator.incidents import (
    apply_server_incidents,
    get_operational_status,
    get_room_incident_effects,
)
from iot_simulator.room_metrics import RoomMetrics, generate_room_metrics
from iot_simulator.server_metrics import ServerMetrics, generate_server_metrics


@dataclass(frozen=True)
class CycleResult:
    timestamp: datetime
    server_count: int
    active_servers: int
    room_alert: bool
    server_alerts: int
    resolved_incidents: int
    generated_incident_id: int | None


def get_previous_room_metrics(session: Session) -> RoomMetrics | None:
    row = session.scalar(
        select(RoomMetric)
        .where(RoomMetric.room_id == 1)
        .order_by(RoomMetric.timestamp.desc(), RoomMetric.id.desc())
        .limit(1)
    )

    if row is None:
        return None

    return RoomMetrics(
        temperature=row.temperature,
        humidity=row.humidity,
        power_consumption=row.power_consumption,
        active_servers=row.active_servers,
        cooling_status=row.cooling_status,
        power_status=row.power_status,
    )


def get_previous_server_metrics(
    session: Session,
    server_id: int,
) -> ServerMetrics | None:
    row = session.scalar(
        select(ServerMetric)
        .where(ServerMetric.server_id == server_id)
        .order_by(ServerMetric.timestamp.desc(), ServerMetric.id.desc())
        .limit(1)
    )

    if row is None:
        return None

    return ServerMetrics(
        cpu_usage=row.cpu_usage,
        ram_usage=row.ram_usage,
        storage_usage=row.storage_usage,
        operational_status=row.operational_status,
    )


class SimulationEngine:
    def __init__(self):
        self.scheduler = RandomIncidentScheduler()

    def run_cycle(self, now: datetime | None = None) -> CycleResult:
        timestamp = now if now is not None else datetime.now(timezone.utc)

        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Cycle timestamp must be timezone-aware")

        timestamp = timestamp.astimezone(timezone.utc)
        previous_schedule = self.scheduler.next_incident_at

        try:
            with SessionLocal.begin() as session:
                result = self._run_cycle(session, timestamp)
        except Exception:
            self.scheduler.next_incident_at = previous_schedule
            raise

        return result

    def _run_cycle(self, session: Session, now: datetime) -> CycleResult:
        room = session.scalar(
            select(Room).where(Room.id == 1).with_for_update()
        )

        if room is None:
            raise RuntimeError("Room not initialized; run database seed first")

        servers = list(
            session.scalars(
                select(Server)
                .where(Server.deleted_at.is_(None))
                .order_by(Server.id)
            )
        )

        resolved = resolve_expired_incidents(session, now)
        generated = self.scheduler.tick(session, room.incident_mode, now)
        room_incidents, server_incidents = group_active_incidents(
            get_active_incidents(session)
        )
        effects = get_room_incident_effects(room_incidents)

        previous_room = get_previous_room_metrics(session)
        room_inputs: list[tuple[str, ServerMetrics]] = []
        server_alerts = 0

        for server in servers:
            active = server_incidents.get(server.id, set())
            previous = get_previous_server_metrics(session, server.id)
            operational_status = get_operational_status(
                server.status,
                active,
                effects.power_available,
            )
            metrics = generate_server_metrics(operational_status, previous)
            metrics = apply_server_incidents(metrics, active)
            alert = evaluate_server_alert(metrics, server.status)
            server_alerts += int(alert)
            room_inputs.append((server.size, metrics))

            session.add(
                ServerMetric(
                    server_id=server.id,
                    timestamp=now,
                    cpu_usage=metrics.cpu_usage,
                    ram_usage=metrics.ram_usage,
                    storage_usage=metrics.storage_usage,
                    operational_status=metrics.operational_status,
                    alert=alert,
                )
            )

        metrics = generate_room_metrics(
            room_inputs,
            power_status=effects.power_available,
            cooling_available=effects.cooling_available,
            previous=previous_room,
            high_humidity=effects.high_humidity,
        )
        room_alert = evaluate_room_alert(metrics, effects.cooling_available)

        session.add(
            RoomMetric(
                room_id=room.id,
                timestamp=now,
                temperature=metrics.temperature,
                humidity=metrics.humidity,
                power_consumption=metrics.power_consumption,
                active_servers=metrics.active_servers,
                cooling_status=metrics.cooling_status,
                power_status=metrics.power_status,
                alert=room_alert,
            )
        )
        room.cooling_status = metrics.cooling_status
        room.power_status = metrics.power_status
        session.flush()

        return CycleResult(
            timestamp=now,
            server_count=len(servers),
            active_servers=metrics.active_servers,
            room_alert=room_alert,
            server_alerts=server_alerts,
            resolved_incidents=resolved,
            generated_incident_id=generated.id if generated else None,
        )
