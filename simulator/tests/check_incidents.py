from iot_common.incident_types import IncidentType

from iot_simulator.server_metrics import (
    ServerMetrics,
    generate_server_metrics,
)
from iot_simulator.incidents import (
    get_operational_status,
    apply_server_incidents,
    get_room_incident_effects,
    apply_humidity_incident,
)


def check_incidents():
    normal_metrics = ServerMetrics(
        cpu_usage=40,
        ram_usage=45,
        storage_usage=35,
        operational_status="ON",
    )

    cpu = apply_server_incidents(normal_metrics, {IncidentType.CPU_OVERLOAD})
    assert 95 <= cpu.cpu_usage <= 100
    assert cpu.ram_usage == 45
    print("CPU overload checks passed")

    ram = apply_server_incidents(normal_metrics, {IncidentType.RAM_OVERLOAD})
    assert 95 <= ram.ram_usage <= 100
    print("RAM overload checks passed")

    storage = apply_server_incidents(normal_metrics, {IncidentType.STORAGE_FULL})
    assert 95 <= storage.storage_usage <= 100
    print("Storage saturation checks passed")

    multiple = apply_server_incidents(
        normal_metrics,
        {
            IncidentType.CPU_OVERLOAD,
            IncidentType.RAM_OVERLOAD,
            IncidentType.STORAGE_FULL,
        },
    )
    assert 95 <= multiple.cpu_usage <= 100
    assert 95 <= multiple.ram_usage <= 100
    assert 95 <= multiple.storage_usage <= 100
    print("Simultaneous incidents checks passed")

    status = get_operational_status("ON", {IncidentType.SERVER_DOWN}, True)
    assert status == "OFF"
    print("Server failure checks passed")

    effects = get_room_incident_effects({IncidentType.POWER_FAILURE})
    assert effects.power_available is False
    status = get_operational_status("ON", set(), effects.power_available)
    assert status == "OFF"
    print("Power failure checks passed")

    effects = get_room_incident_effects({IncidentType.COOLING_FAILURE})
    assert effects.cooling_available is False
    assert effects.power_available is True
    print("Cooling failure checks passed")

    effects = get_room_incident_effects({IncidentType.HIGH_HUMIDITY})
    assert effects.high_humidity is True
    humidity = apply_humidity_incident(45, True)
    assert humidity == 47
    assert apply_humidity_incident(84, True) == 85
    assert apply_humidity_incident(45, False) == 45
    print("High humidity checks passed")

    stopped = generate_server_metrics("OFF", normal_metrics)
    stopped = apply_server_incidents(
        stopped,
        {IncidentType.CPU_OVERLOAD, IncidentType.RAM_OVERLOAD},
    )
    assert stopped.cpu_usage == 0
    assert stopped.ram_usage == 0
    print("Incident priority checks passed")

    recovered = generate_server_metrics("ON", multiple)
    assert recovered.cpu_usage < multiple.cpu_usage
    assert recovered.ram_usage < multiple.ram_usage
    assert recovered.storage_usage < multiple.storage_usage
    print("Progressive recovery checks passed")

    assert normal_metrics.cpu_usage == 40
    assert normal_metrics.ram_usage == 45
    assert normal_metrics.storage_usage == 35
    print("Original metrics checks passed")

    print("\nAll incident checks passed")


if __name__ == "__main__":
    check_incidents()
