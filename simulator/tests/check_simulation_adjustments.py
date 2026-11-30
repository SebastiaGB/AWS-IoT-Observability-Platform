from iot_simulator.alerts import (
    evaluate_room_alert,
    evaluate_server_alert,
)
from iot_simulator.room_metrics import generate_room_metrics
from iot_simulator.server_metrics import (
    ServerMetrics,
    generate_server_metrics,
)


def check_humidity():
    room = generate_room_metrics([])

    for _ in range(30):
        previous_humidity = room.humidity
        room = generate_room_metrics(
            [],
            previous=room,
            high_humidity=True,
        )

        assert room.humidity >= previous_humidity
        assert room.humidity <= 85

    assert room.humidity == 85
    assert evaluate_room_alert(room)
    print("Humidity accumulation checks passed")

    for _ in range(120):
        room = generate_room_metrics(
            [],
            previous=room,
            high_humidity=False,
        )

    assert 40 <= room.humidity <= 55
    assert not evaluate_room_alert(room)
    print("Humidity recovery checks passed")


def check_storage():
    metrics = ServerMetrics(
        cpu_usage=40,
        ram_usage=45,
        storage_usage=100,
        operational_status="ON",
    )

    assert evaluate_server_alert(metrics, "ON")

    for _ in range(4):
        previous_storage = metrics.storage_usage
        metrics = generate_server_metrics("ON", metrics)
        assert metrics.storage_usage < previous_storage

    assert metrics.storage_usage == 88
    assert not evaluate_server_alert(metrics, "ON")
    print("Storage alert recovery checks passed")

    for _ in range(6):
        metrics = generate_server_metrics("ON", metrics)

    assert metrics.storage_usage == 70
    print("Storage progressive recovery checks passed")

    previous_storage = metrics.storage_usage
    metrics = generate_server_metrics("ON", metrics)
    assert abs(metrics.storage_usage - previous_storage) <= 0.100001
    print("Normal storage variation checks passed")


def check_thermal_calibration():
    metrics = ServerMetrics(
        cpu_usage=60,
        ram_usage=50,
        storage_usage=40,
        operational_status="ON",
    )

    servers = [("LARGE", metrics) for _ in range(12)]
    room = generate_room_metrics(servers)
    temperatures = []

    for _ in range(720):
        room = generate_room_metrics(servers, previous=room)
        temperatures.append(room.temperature)
        assert 18 <= room.temperature <= 27
        assert room.active_servers == 12

    print("Thermal stability checks passed")
    print(
        f"Normal temperature range: "
        f"{min(temperatures):.2f} - "
        f"{max(temperatures):.2f} °C"
    )

    initial_temperature = room.temperature

    for _ in range(30):
        room = generate_room_metrics(
            servers,
            cooling_available=False,
            previous=room,
        )

    assert room.temperature > initial_temperature
    assert room.cooling_status is False
    assert evaluate_room_alert(room, cooling_available=False)
    print(f"Temperature after cooling failure: {room.temperature} °C")
    print("Cooling failure checks passed")

    for _ in range(120):
        room = generate_room_metrics(
            servers,
            cooling_available=True,
            previous=room,
        )

    assert 18 <= room.temperature <= 27
    print("Thermal recovery checks passed")


if __name__ == "__main__":
    check_humidity()
    check_storage()
    check_thermal_calibration()
    print("\nAll simulation adjustment checks passed")
