import random

from dataclasses import dataclass, replace

from iot_common.incident_types import IncidentType

from iot_simulator.config import (
    INCIDENT_USAGE_MIN,
    INCIDENT_USAGE_MAX,
    INCIDENT_HUMIDITY_MAX,
    INCIDENT_HUMIDITY_INCREASE,
)
from iot_simulator.server_metrics import ServerMetrics


@dataclass(frozen=True)
class RoomIncidentEffects:
    power_available: bool
    cooling_available: bool
    high_humidity: bool


def get_operational_status(
    requested_status: str,
    active_incidents: set[IncidentType],
    power_available: bool,
) -> str:
    if not power_available:
        return "OFF"

    if IncidentType.SERVER_DOWN in active_incidents:
        return "OFF"

    return requested_status


def apply_server_incidents(
    metrics: ServerMetrics,
    active_incidents: set[IncidentType],
) -> ServerMetrics:
    if metrics.operational_status == "OFF":
        return metrics

    result = replace(metrics)

    if IncidentType.CPU_OVERLOAD in active_incidents:
        result.cpu_usage = round(
            random.uniform(INCIDENT_USAGE_MIN, INCIDENT_USAGE_MAX),
            2,
        )

    if IncidentType.RAM_OVERLOAD in active_incidents:
        result.ram_usage = round(
            random.uniform(INCIDENT_USAGE_MIN, INCIDENT_USAGE_MAX),
            2,
        )

    if IncidentType.STORAGE_FULL in active_incidents:
        result.storage_usage = round(
            random.uniform(INCIDENT_USAGE_MIN, INCIDENT_USAGE_MAX),
            2,
        )

    return result


def get_room_incident_effects(
    active_incidents: set[IncidentType],
) -> RoomIncidentEffects:
    return RoomIncidentEffects(
        power_available=IncidentType.POWER_FAILURE not in active_incidents,
        cooling_available=IncidentType.COOLING_FAILURE not in active_incidents,
        high_humidity=IncidentType.HIGH_HUMIDITY in active_incidents,
    )


def apply_humidity_incident(
    humidity: float,
    high_humidity: bool,
) -> float:
    if not high_humidity:
        return humidity

    return round(
        min(
            humidity + INCIDENT_HUMIDITY_INCREASE,
            INCIDENT_HUMIDITY_MAX,
        ),
        2,
    )
