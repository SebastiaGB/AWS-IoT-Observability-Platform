import random

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from iot_common.models import Incident, Server
from iot_common.incident_types import (
    IncidentType,
    ROOM_INCIDENT_TYPES,
    SERVER_INCIDENT_TYPES,
)
from iot_simulator.config import (
    INCIDENT_MIN_INTERVAL_SECONDS,
    INCIDENT_MAX_INTERVAL_SECONDS,
    INCIDENT_MIN_DURATION_SECONDS,
    INCIDENT_MAX_DURATION_SECONDS,
)


def get_active_incidents(
    session: Session,
) -> list[Incident]:
    statement = select(Incident).where(
        Incident.status == "ACTIVE"
    )

    return list(session.scalars(statement))


def resolve_expired_incidents(
    session: Session,
    now: datetime,
) -> int:
    statement = select(Incident).where(
        Incident.status == "ACTIVE",
        Incident.expires_at <= now,
    )

    incidents = list(session.scalars(statement))

    for incident in incidents:
        incident.status = "RESOLVED"
        incident.resolved_at = now
        incident.resolution_type = "AUTOMATIC"

    session.flush()

    return len(incidents)


def get_random_interval() -> timedelta:
    return timedelta(
        seconds=random.randint(
            INCIDENT_MIN_INTERVAL_SECONDS,
            INCIDENT_MAX_INTERVAL_SECONDS,
        )
    )


def generate_random_incident(
    session: Session,
    now: datetime,
) -> Incident | None:
    active_incidents = get_active_incidents(session)

    existing = {
        (incident.type, incident.server_id)
        for incident in active_incidents
    }

    statement = select(Server).where(
        Server.deleted_at.is_(None),
        Server.status == "ON",
    )

    servers = list(session.scalars(statement))
    candidates = []

    for incident_type in ROOM_INCIDENT_TYPES:
        candidate = (incident_type.value, None)

        if candidate not in existing:
            candidates.append(candidate)

    for server in servers:
        for incident_type in SERVER_INCIDENT_TYPES:
            candidate = (incident_type.value, server.id)

            if candidate not in existing:
                candidates.append(candidate)

    if not candidates:
        return None

    incident_type, server_id = random.choice(candidates)
    duration = random.randint(
        INCIDENT_MIN_DURATION_SECONDS,
        INCIDENT_MAX_DURATION_SECONDS,
    )

    incident = Incident(
        type=incident_type,
        server_id=server_id,
        origin="RANDOM",
        status="ACTIVE",
        created_at=now,
        expires_at=now + timedelta(seconds=duration),
    )

    session.add(incident)
    session.flush()

    return incident


class RandomIncidentScheduler:
    def __init__(self):
        self.next_incident_at: datetime | None = None

    def tick(
        self,
        session: Session,
        mode: str,
        now: datetime,
    ) -> Incident | None:
        if mode != "RANDOM":
            self.next_incident_at = None
            return None

        if self.next_incident_at is None:
            self.next_incident_at = now + get_random_interval()
            return None

        if now < self.next_incident_at:
            return None

        incident = generate_random_incident(session, now)
        self.next_incident_at = now + get_random_interval()

        return incident


def group_active_incidents(
    incidents: list[Incident],
) -> tuple[
    set[IncidentType],
    dict[int, set[IncidentType]],
]:
    room_incidents = set()
    server_incidents = {}

    for incident in incidents:
        incident_type = IncidentType(incident.type)

        if incident.server_id is None:
            room_incidents.add(incident_type)
        else:
            server_incidents.setdefault(
                incident.server_id,
                set(),
            ).add(incident_type)

    return room_incidents, server_incidents
