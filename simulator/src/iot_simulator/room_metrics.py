from dataclasses import dataclass

from iot_simulator.config import (
    INITIAL_TEMPERATURE,
    INITIAL_HUMIDITY,
    COOLING_ON_TEMPERATURE,
    COOLING_OFF_TEMPERATURE,
    BASE_ROOM_POWER_W,
    COOLING_POWER_W,
    AMBIENT_TEMPERATURE,
    HEAT_FACTOR,
    COOLING_EFFECT,
    THERMAL_EXCHANGE_FACTOR,
    NORMAL_HUMIDITY_MIN,
    NORMAL_HUMIDITY_MAX,
    HUMIDITY_VARIATION,
)

from iot_simulator.server_metrics import (
    ServerMetrics,
    calculate_power_consumption,
    fluctuate,
)
from iot_simulator.incidents import apply_humidity_incident


@dataclass
class RoomMetrics:
    temperature: float
    humidity: float
    power_consumption: float
    active_servers: int
    cooling_status: bool
    power_status: bool


def regulate_cooling(
    temperature: float,
    previous_status: bool,
    power_status: bool,
) -> bool:

    if not power_status:
        return False

    if temperature >= COOLING_ON_TEMPERATURE:
        return True

    if temperature <= COOLING_OFF_TEMPERATURE:
        return False

    return previous_status


def generate_room_metrics(
    servers: list[tuple[str, ServerMetrics]],
    power_status: bool = True,
    cooling_available: bool = True,
    previous: RoomMetrics | None = None,
    high_humidity: bool = False,
) -> RoomMetrics:

    temperature = (
        previous.temperature
        if previous is not None
        else INITIAL_TEMPERATURE
    )

    humidity = (
        previous.humidity
        if previous is not None
        else INITIAL_HUMIDITY
    )

    previous_cooling = (
        previous.cooling_status
        if previous is not None
        else True
    )

    active_servers = 0
    server_power = 0.0

    if power_status:

        for size, metrics in servers:

            if metrics.operational_status == "ON":
                active_servers += 1

            server_power += calculate_power_consumption(
                size,
                metrics,
            )

    cooling_status = (
        cooling_available
        and regulate_cooling(
            temperature,
            previous_cooling,
            power_status,
        )
    )

    total_power = 0.0

    if power_status:
        total_power = BASE_ROOM_POWER_W + server_power

        if cooling_status:
            total_power += COOLING_POWER_W

    generated_heat = server_power * HEAT_FACTOR

    cooling_reduction = (
        COOLING_EFFECT if cooling_status else 0.0
    )

    thermal_exchange = (
        AMBIENT_TEMPERATURE - temperature
    ) * THERMAL_EXCHANGE_FACTOR

    temperature += (
        generated_heat
        - cooling_reduction
        + thermal_exchange
    )

    if high_humidity:
        humidity = apply_humidity_incident(
            humidity,
            True,
        )
    else:
        humidity = fluctuate(
            humidity,
            NORMAL_HUMIDITY_MIN,
            NORMAL_HUMIDITY_MAX,
            HUMIDITY_VARIATION,
        )

    return RoomMetrics(
        temperature=round(temperature, 2),
        humidity=round(humidity, 2),
        power_consumption=round(total_power, 2),
        active_servers=active_servers,
        cooling_status=cooling_status,
        power_status=power_status,
    )
