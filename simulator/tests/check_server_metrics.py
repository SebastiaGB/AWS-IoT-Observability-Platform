from iot_simulator.server_metrics import (
    ServerMetrics,
    calculate_power_consumption,
    generate_server_metrics,
)


def check_server_metrics():

    for size in ("SMALL", "MEDIUM", "LARGE"):

        metrics = generate_server_metrics("ON")

        print(f"\nServer size: {size}")
        print(metrics)

        for cycle in range(5):

            metrics = generate_server_metrics(
                operational_status="ON",
                previous=metrics,
            )

            power = calculate_power_consumption(
                size,
                metrics,
            )

            print(
                f"Cycle {cycle + 1} | "
                f"CPU: {metrics.cpu_usage}% | "
                f"RAM: {metrics.ram_usage}% | "
                f"Storage: {metrics.storage_usage}% | "
                f"Power: {power} W"
            )

            assert 10 <= metrics.cpu_usage <= 60
            assert 20 <= metrics.ram_usage <= 65
            assert 20 <= metrics.storage_usage <= 70

        stopped = generate_server_metrics(
            operational_status="OFF",
            previous=metrics,
        )

        assert stopped.cpu_usage == 0
        assert stopped.ram_usage == 0
        assert stopped.storage_usage == metrics.storage_usage

        assert calculate_power_consumption(
            size, stopped
        ) == 0

    # Compare power with identical workload
    fixed_metrics = ServerMetrics(
        cpu_usage=50,
        ram_usage=40,
        storage_usage=30,
        operational_status="ON",
    )

    small = calculate_power_consumption(
        "SMALL", fixed_metrics
    )

    medium = calculate_power_consumption(
        "MEDIUM", fixed_metrics
    )

    large = calculate_power_consumption(
        "LARGE", fixed_metrics
    )

    assert small == 100
    assert medium == 165
    assert large == 285
    assert small < medium < large

    print("\nAll server metrics checks passed")


if __name__ == "__main__":
    check_server_metrics()
