import random
from dataclasses import dataclass

from iot_common.profiles import get_server_profile
from iot_simulator.config import (
    NORMAL_STORAGE_MIN,
    NORMAL_STORAGE_MAX,
    STORAGE_VARIATION,
    STORAGE_RECOVERY_VARIATION,
)


@dataclass
class ServerMetrics:
    cpu_usage: float
    ram_usage: float
    storage_usage: float
    operational_status: str


def fluctuate(
    value: float,
    minimum: float,
    maximum: float,
    variation: float,
) -> float:

    target = min(max(value, minimum), maximum)
    difference = target - value

    if difference > variation:
        return round(value + variation, 2)

    if difference < -variation:
        return round(value - variation, 2)

    new_value = value + random.uniform(
        -variation,
        variation,
    )

    return round(
        min(max(new_value, minimum), maximum),
        2,
    )


def generate_storage_usage(
    previous_usage: float,
) -> float:
    if previous_usage > NORMAL_STORAGE_MAX:
        return round(
            max(
                previous_usage - STORAGE_RECOVERY_VARIATION,
                NORMAL_STORAGE_MAX,
            ),
            2,
        )

    return fluctuate(
        previous_usage,
        NORMAL_STORAGE_MIN,
        NORMAL_STORAGE_MAX,
        STORAGE_VARIATION,
    )


def generate_server_metrics(
    operational_status: str,
    previous: ServerMetrics | None = None,
) -> ServerMetrics:

    if operational_status not in {"ON", "OFF"}:
        raise ValueError("Invalid operational status")

    if operational_status == "OFF":
        return ServerMetrics(
            cpu_usage=0.0,
            ram_usage=0.0,
            storage_usage=(
                previous.storage_usage
                if previous is not None
                else 20.0
            ),
            operational_status="OFF",
        )

    if previous is None:
        return ServerMetrics(
            cpu_usage=round(random.uniform(10, 60), 2),
            ram_usage=round(random.uniform(20, 65), 2),
            storage_usage=round(
                random.uniform(
                    NORMAL_STORAGE_MIN,
                    NORMAL_STORAGE_MAX,
                ),
                2,
            ),
            operational_status="ON",
        )

    return ServerMetrics(
        cpu_usage=fluctuate(
            previous.cpu_usage, 10, 60, 5
        ),
        ram_usage=fluctuate(
            previous.ram_usage, 20, 65, 3
        ),
        storage_usage=generate_storage_usage(
            previous.storage_usage
        ),
        operational_status="ON",
    )


def calculate_power_consumption(
    size: str,
    metrics: ServerMetrics,
) -> float:

    if metrics.operational_status == "OFF":
        return 0.0

    profile = get_server_profile(size)

    power_range = (
        profile.max_power_w - profile.min_power_w
    )

    consumption = (
        profile.min_power_w
        + power_range * (metrics.cpu_usage / 100)
    )

    return round(consumption, 2)
