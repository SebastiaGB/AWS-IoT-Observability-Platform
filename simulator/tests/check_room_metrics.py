from iot_simulator.server_metrics import ServerMetrics

from iot_simulator.room_metrics import (
    RoomMetrics,
    generate_room_metrics,
    regulate_cooling,
)


def check_room_metrics():

    metrics = ServerMetrics(
        cpu_usage=50,
        ram_usage=40,
        storage_usage=30,
        operational_status="ON",
    )

    servers = [
        ("SMALL", metrics),
        ("MEDIUM", metrics),
        ("LARGE", metrics),
    ]

    # Test automatic cooling

    assert regulate_cooling(25, False, True) is True
    assert regulate_cooling(22, True, True) is False

    assert regulate_cooling(23, True, True) is True
    assert regulate_cooling(23, False, True) is False

    assert regulate_cooling(30, True, False) is False

    print("Automatic cooling checks passed")

    # Test room metrics

    room = generate_room_metrics(servers)

    assert room.active_servers == 3
    assert room.power_consumption == 900
    assert room.cooling_status is True
    assert room.power_status is True

    print("Normal room metrics checks passed")
    print(room)

    # Test cooling failure

    failed_cooling = generate_room_metrics(
        servers,
        cooling_available=False,
        previous=room,
    )

    assert failed_cooling.cooling_status is False
    assert failed_cooling.power_consumption == 600
    assert failed_cooling.temperature > room.temperature

    print("Cooling failure checks passed")

    # Test electrical failure

    power_failure = generate_room_metrics(
        servers,
        power_status=False,
        previous=room,
    )

    assert power_failure.active_servers == 0
    assert power_failure.power_consumption == 0
    assert power_failure.cooling_status is False
    assert power_failure.power_status is False

    print("Power failure checks passed")

    # Test adding a server

    expanded_room = generate_room_metrics(
        servers + [("LARGE", metrics)],
        previous=RoomMetrics(
            temperature=23,
            humidity=45,
            power_consumption=900,
            active_servers=3,
            cooling_status=True,
            power_status=True,
        ),
    )

    assert expanded_room.active_servers == 4
    assert expanded_room.power_consumption == 1185

    print("Server expansion checks passed")

    # Test humidity variation

    assert 40 <= room.humidity <= 55
    assert abs(room.humidity - 45) <= 0.31

    print("Humidity checks passed")

    print("\nAll room metrics checks passed")


if __name__ == "__main__":
    check_room_metrics()
