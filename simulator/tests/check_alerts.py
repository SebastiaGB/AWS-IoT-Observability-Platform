from dataclasses import replace

from iot_simulator.alerts import (
    evaluate_room_alert,
    evaluate_server_alert,
)
from iot_simulator.room_metrics import RoomMetrics
from iot_simulator.server_metrics import ServerMetrics


def check_alerts():
    normal_room = RoomMetrics(
        temperature=23,
        humidity=45,
        power_consumption=900,
        active_servers=3,
        cooling_status=True,
        power_status=True,
    )

    normal_server = ServerMetrics(
        cpu_usage=40,
        ram_usage=45,
        storage_usage=35,
        operational_status="ON",
    )

    assert not evaluate_room_alert(normal_room)
    assert not evaluate_server_alert(normal_server, "ON")
    print("Normal operation checks passed")

    assert evaluate_room_alert(replace(normal_room, temperature=28))
    assert evaluate_room_alert(replace(normal_room, temperature=17))
    assert not evaluate_room_alert(replace(normal_room, temperature=27))
    assert not evaluate_room_alert(replace(normal_room, temperature=18))
    print("Temperature alert checks passed")

    assert evaluate_room_alert(replace(normal_room, humidity=65))
    assert evaluate_room_alert(replace(normal_room, humidity=35))
    assert not evaluate_room_alert(replace(normal_room, humidity=60))
    assert not evaluate_room_alert(replace(normal_room, humidity=40))
    print("Humidity alert checks passed")

    assert evaluate_room_alert(
        replace(
            normal_room,
            power_status=False,
            cooling_status=False,
        )
    )
    print("Power failure alert checks passed")

    assert not evaluate_room_alert(
        replace(normal_room, cooling_status=False)
    )
    assert evaluate_room_alert(
        replace(normal_room, cooling_status=False),
        cooling_available=False,
    )
    print("Cooling alert checks passed")

    assert evaluate_server_alert(
        replace(normal_server, cpu_usage=90),
        "ON",
    )
    assert not evaluate_server_alert(
        replace(normal_server, cpu_usage=89),
        "ON",
    )
    print("CPU alert checks passed")

    assert evaluate_server_alert(
        replace(normal_server, ram_usage=95),
        "ON",
    )
    print("RAM alert checks passed")

    assert evaluate_server_alert(
        replace(normal_server, storage_usage=95),
        "ON",
    )
    print("Storage alert checks passed")

    stopped = replace(
        normal_server,
        cpu_usage=0,
        ram_usage=0,
        operational_status="OFF",
    )
    assert evaluate_server_alert(stopped, "ON")
    print("Unexpected shutdown checks passed")

    assert not evaluate_server_alert(stopped, "OFF")
    print("Voluntary shutdown checks passed")

    assert evaluate_server_alert(
        replace(stopped, storage_usage=95),
        "OFF",
    )
    print("Offline storage alert checks passed")

    overloaded = replace(normal_server, cpu_usage=98)
    assert evaluate_server_alert(overloaded, "ON")

    recovered = replace(overloaded, cpu_usage=85)
    assert not evaluate_server_alert(recovered, "ON")
    print("Recovery checks passed")

    print("\nAll alert checks passed")


if __name__ == "__main__":
    check_alerts()
