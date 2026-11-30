import json
import logging
from datetime import datetime, timezone
from threading import Event
from unittest.mock import Mock, patch

from sqlalchemy.exc import OperationalError, ProgrammingError

from iot_simulator import main as entrypoint
from iot_simulator.engine import CycleResult
from iot_simulator.logging_config import JsonFormatter


def temporary_error():
    return OperationalError(None, None, Exception("test-secret"))


def check_maintenance():
    result = {"room_metrics_deleted": 1, "server_metrics_deleted": 2}

    with (
        patch.object(entrypoint, "monotonic", return_value=0) as clock,
        patch.object(
            entrypoint,
            "cleanup_old_metrics",
            side_effect=[temporary_error(), result, result],
        ) as cleanup,
    ):
        scheduler = entrypoint.MaintenanceScheduler()
        scheduler.tick()
        assert cleanup.call_count == 1
        assert scheduler.next_cleanup_at == 60
        clock.return_value = 59
        scheduler.tick()
        assert cleanup.call_count == 1
        clock.return_value = 60
        scheduler.tick()
        assert cleanup.call_count == 2
        assert scheduler.next_cleanup_at == 86460
        clock.return_value = 86459
        scheduler.tick()
        assert cleanup.call_count == 2
        clock.return_value = 86460
        scheduler.tick()
        assert cleanup.call_count == 3

    print("Maintenance scheduling and retry checks passed")


def check_cycle_recovery():
    stop = Event()
    simulation = Mock()
    maintenance = Mock()
    result = CycleResult(
        datetime.now(timezone.utc),
        3,
        3,
        False,
        0,
        1,
        42,
    )

    simulation.run_cycle.side_effect = [temporary_error(), result]
    waits = []

    def wait(seconds):
        waits.append(seconds)
        if len(waits) == 2:
            stop.set()
        return stop.is_set()

    with (
        patch.object(entrypoint, "monotonic", return_value=0),
        patch.object(stop, "wait", side_effect=wait),
        patch.object(entrypoint, "log_event") as log,
    ):
        entrypoint.run_loop(simulation, stop, maintenance=maintenance)

    assert simulation.run_cycle.call_count == 2
    maintenance.tick.assert_called_once_with()
    events = [call.args[2] for call in log.call_args_list]
    assert "cycle_retry" in events
    assert "incident_generated" in events
    assert "incidents_resolved" in events
    assert waits[0] == 10
    print("Transient cycle recovery checks passed")


def check_fatal_errors():
    fatal = ProgrammingError(None, None, Exception("test-secret"))
    assert not entrypoint.is_transient_database_error(fatal)
    simulation = Mock()
    simulation.run_cycle.side_effect = fatal

    try:
        entrypoint.run_loop(simulation, Event())
    except ProgrammingError:
        pass
    else:
        raise AssertionError("Fatal database error was suppressed")

    simulation.run_cycle.assert_called_once_with()

    with (
        patch.object(entrypoint, "monotonic", return_value=0),
        patch.object(entrypoint, "cleanup_old_metrics", side_effect=fatal),
    ):
        try:
            entrypoint.MaintenanceScheduler().tick()
        except ProgrammingError:
            pass
        else:
            raise AssertionError("Fatal maintenance error was suppressed")

    print("Fatal error checks passed")


def check_json_logs():
    record = logging.LogRecord(
        "test",
        logging.WARNING,
        __file__,
        1,
        "cycle_retry",
        (),
        None,
    )
    record.fields = {
        "error_type": "OperationalError",
        "sqlstate": None,
    }
    payload = json.loads(JsonFormatter().format(record))
    assert payload["event"] == "cycle_retry"
    assert payload["service"] == "iot-simulator"
    assert payload["level"] == "WARNING"
    assert (
        datetime.fromisoformat(payload["timestamp"])
        .utcoffset()
        .total_seconds()
        == 0
    )

    with patch.object(entrypoint, "log_event") as log:
        entrypoint.report_error(
            "cycle_retry",
            temporary_error(),
            logging.WARNING,
        )
        assert "test-secret" not in repr(log.call_args)

    print("JSON logging and secret exclusion checks passed")


if __name__ == "__main__":
    check_maintenance()
    check_cycle_recovery()
    check_fatal_errors()
    check_json_logs()
    print("All maintenance checks passed")
