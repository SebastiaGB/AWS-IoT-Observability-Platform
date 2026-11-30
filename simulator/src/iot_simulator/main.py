import logging
import signal
from threading import Event
from time import monotonic

from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError

from iot_common.database.connection import engine as database_engine
from iot_common.database.retention import cleanup_old_metrics
from iot_simulator.config import (
    CLEANUP_INTERVAL_SECONDS,
    MAINTENANCE_RETRY_SECONDS,
    SIMULATION_INTERVAL_SECONDS,
)
from iot_simulator.engine import SimulationEngine
from iot_simulator.logging_config import configure_logging, log_event

logger = logging.getLogger("iot_simulator.main")


def sqlstate(exc):
    return getattr(getattr(exc, "orig", None), "sqlstate", None)


def is_transient_database_error(exc):
    if not isinstance(exc, DBAPIError):
        return False

    state = sqlstate(exc)
    if state:
        return state.startswith("08") or state in {
            "40001",
            "40P01",
            "55P03",
            "57P01",
            "57P02",
            "57P03",
            "53300",
        }

    return exc.connection_invalidated or isinstance(
        exc,
        (OperationalError, InterfaceError),
    )


def report_error(event, exc, level):
    log_event(
        logger,
        level,
        event,
        error_type=type(exc).__name__,
        sqlstate=sqlstate(exc),
    )


class MaintenanceScheduler:
    def __init__(self):
        self.next_cleanup_at = monotonic()

    def tick(self):
        if monotonic() < self.next_cleanup_at:
            return

        try:
            result = cleanup_old_metrics()
        except DBAPIError as exc:
            if not is_transient_database_error(exc):
                raise

            report_error("cleanup_retry", exc, logging.WARNING)
            self.next_cleanup_at = monotonic() + MAINTENANCE_RETRY_SECONDS
            return

        self.next_cleanup_at = monotonic() + CLEANUP_INTERVAL_SECONDS
        log_event(logger, logging.INFO, "cleanup_completed", **result)


def run_loop(
    simulation: SimulationEngine,
    stop_event: Event,
    interval: float = SIMULATION_INTERVAL_SECONDS,
    maintenance: MaintenanceScheduler | None = None,
) -> None:
    if interval <= 0:
        raise ValueError("Simulation interval must be positive")

    next_cycle = monotonic()
    while not stop_event.is_set():
        try:
            result = simulation.run_cycle()
        except DBAPIError as exc:
            if not is_transient_database_error(exc):
                raise

            report_error("cycle_retry", exc, logging.WARNING)
        else:
            log_event(
                logger,
                logging.DEBUG,
                "cycle_completed",
                server_count=result.server_count,
                active_servers=result.active_servers,
                room_alert=result.room_alert,
                server_alerts=result.server_alerts,
            )

            if result.generated_incident_id is not None:
                log_event(
                    logger,
                    logging.INFO,
                    "incident_generated",
                    incident_id=result.generated_incident_id,
                )

            if result.resolved_incidents:
                log_event(
                    logger,
                    logging.INFO,
                    "incidents_resolved",
                    count=result.resolved_incidents,
                )

            if maintenance is not None and not stop_event.is_set():
                maintenance.tick()

        if stop_event.is_set():
            break

        next_cycle += interval
        now = monotonic()
        if next_cycle < now:
            missed = int((now - next_cycle) // interval) + 1
            next_cycle += missed * interval

        stop_event.wait(max(0.0, next_cycle - now))


def main() -> None:
    configure_logging()
    stop_event = Event()

    def request_stop(signum, frame):
        stop_event.set()

    previous_handlers = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[sig] = signal.signal(sig, request_stop)

        simulation = SimulationEngine()
        maintenance = MaintenanceScheduler()
        log_event(logger, logging.INFO, "simulation_started")
        run_loop(simulation, stop_event, maintenance=maintenance)
    except Exception as exc:
        report_error("simulation_failed", exc, logging.ERROR)
        raise SystemExit(1) from None
    finally:
        try:
            database_engine.dispose()
        finally:
            for sig, handler in previous_handlers.items():
                signal.signal(sig, handler)

            log_event(logger, logging.INFO, "simulation_stopped")


if __name__ == "__main__":
    main()
