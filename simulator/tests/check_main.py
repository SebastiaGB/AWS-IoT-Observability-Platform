import signal
from threading import Event
from unittest.mock import Mock, patch

from iot_simulator import main as entrypoint


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.waits = []

    def monotonic(self):
        return self.now

    def wait(self, seconds):
        self.waits.append(seconds)
        self.now += seconds
        return False


def check_cadence(duration, expected_starts, expected_waits):
    clock = FakeClock()
    stop = Event()
    simulation = Mock()
    simulation.run_cycle.return_value.generated_incident_id = None
    simulation.run_cycle.return_value.resolved_incidents = 0
    starts = []

    def cycle():
        starts.append(clock.now)
        clock.now += duration

        if len(starts) == 3:
            stop.set()

        return simulation.run_cycle.return_value

    simulation.run_cycle.side_effect = cycle

    with (
        patch.object(entrypoint, "monotonic", clock.monotonic),
        patch.object(stop, "wait", clock.wait),
    ):
        entrypoint.run_loop(simulation, stop, interval=10)

    assert starts == expected_starts, starts
    assert clock.waits == expected_waits, clock.waits
    assert simulation.run_cycle.call_count == 3


def check_stop_during_wait():
    stop = Event()
    simulation = Mock()
    simulation.run_cycle.return_value.generated_incident_id = None
    simulation.run_cycle.return_value.resolved_incidents = 0

    def interrupt_wait(seconds):
        stop.set()
        return True

    with patch.object(stop, "wait", side_effect=interrupt_wait):
        entrypoint.run_loop(simulation, stop)

    assert simulation.run_cycle.call_count == 1


def check_signals_and_cleanup(sig):
    original_handler = signal.getsignal(sig)

    def fake_loop(simulation, stop_event, maintenance=None):
        assert not stop_event.is_set()
        assert isinstance(maintenance, entrypoint.MaintenanceScheduler)
        signal.raise_signal(sig)
        assert stop_event.is_set()

    with (
        patch.object(entrypoint, "SimulationEngine") as constructor,
        patch.object(entrypoint, "run_loop", side_effect=fake_loop) as loop,
        patch.object(entrypoint.database_engine, "dispose") as dispose,
    ):
        entrypoint.main()
        constructor.assert_called_once_with()
        assert loop.call_args.args[0] is constructor.return_value
        dispose.assert_called_once_with()

    assert signal.getsignal(sig) == original_handler


def check_error_cleanup():
    with (
        patch.object(entrypoint, "SimulationEngine"),
        patch.object(
            entrypoint,
            "run_loop",
            side_effect=RuntimeError("test error"),
        ),
        patch.object(entrypoint.database_engine, "dispose") as dispose,
    ):
        try:
            entrypoint.main()
        except SystemExit as exc:
            assert exc.code == 1
        else:
            raise AssertionError("Expected nonzero exit")

        dispose.assert_called_once_with()


def check_preexisting_stop():
    stop = Event()
    stop.set()
    simulation = Mock()
    entrypoint.run_loop(simulation, stop)
    simulation.run_cycle.assert_not_called()


if __name__ == "__main__":
    check_cadence(2, [0, 10, 20], [8, 8])
    print("Fixed cadence checks passed")
    check_cadence(12, [0, 20, 40], [8, 8])
    print("Overrun handling checks passed")
    check_stop_during_wait()
    check_preexisting_stop()
    print("Stop event checks passed")
    check_signals_and_cleanup(signal.SIGINT)
    check_signals_and_cleanup(signal.SIGTERM)
    print("Signal handling checks passed")
    check_error_cleanup()
    print("Error cleanup checks passed")
    print("\nAll continuous execution checks passed")
