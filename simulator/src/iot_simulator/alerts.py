from iot_simulator.config import (
    ALERT_TEMPERATURE_MIN,
    ALERT_TEMPERATURE_MAX,
    ALERT_HUMIDITY_MIN,
    ALERT_HUMIDITY_MAX,
    ALERT_CPU_THRESHOLD,
    ALERT_RAM_THRESHOLD,
    ALERT_STORAGE_THRESHOLD,
)
from iot_simulator.room_metrics import RoomMetrics
from iot_simulator.server_metrics import ServerMetrics


def evaluate_room_alert(
    metrics: RoomMetrics,
    cooling_available: bool = True,
) -> bool:
    temperature_alert = not (
        ALERT_TEMPERATURE_MIN
        <= metrics.temperature
        <= ALERT_TEMPERATURE_MAX
    )

    humidity_alert = not (
        ALERT_HUMIDITY_MIN
        <= metrics.humidity
        <= ALERT_HUMIDITY_MAX
    )

    power_alert = not metrics.power_status
    cooling_alert = not cooling_available

    return any((
        temperature_alert,
        humidity_alert,
        power_alert,
        cooling_alert,
    ))


def evaluate_server_alert(
    metrics: ServerMetrics,
    requested_status: str,
) -> bool:
    unexpected_shutdown = (
        requested_status == "ON"
        and metrics.operational_status == "OFF"
    )

    storage_alert = (
        metrics.storage_usage >= ALERT_STORAGE_THRESHOLD
    )

    if metrics.operational_status == "OFF":
        return unexpected_shutdown or storage_alert

    cpu_alert = metrics.cpu_usage >= ALERT_CPU_THRESHOLD
    ram_alert = metrics.ram_usage >= ALERT_RAM_THRESHOLD

    return any((
        unexpected_shutdown,
        cpu_alert,
        ram_alert,
        storage_alert,
    ))
