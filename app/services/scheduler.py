"""Background thread that runs due connector syncs and removes old log entries."""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable

from app.config import SETTINGS
from app.core.logs import prune_logs
from app.db.connection import get_conn
from app.services.connector_service import close_interrupted_runs, run_due_syncs
from app.services.log_export import last_copied_log_id

logger = logging.getLogger("pramaan")

CHECK_INTERVAL_SECONDS = 60
PRUNE_INTERVAL_SECONDS = 24 * 60 * 60


def start_scheduler(log_retention_days: int) -> Callable[[], None]:
    """Start the background thread. Returns a stop function."""
    stop_event = threading.Event()
    conn = get_conn()
    try:
        close_interrupted_runs(conn)
    finally:
        conn.close()

    def loop() -> None:
        next_prune = 0.0
        while not stop_event.is_set():
            try:
                if time.monotonic() >= next_prune:
                    conn = get_conn()
                    try:
                        prune_logs(conn, log_retention_days, last_copied_log_id(conn) if SETTINGS.mongodb_uri else None)
                    finally:
                        conn.close()
                    next_prune = time.monotonic() + PRUNE_INTERVAL_SECONDS
                run_due_syncs()
            except Exception:
                logger.exception("The connector scheduler hit an unexpected error", extra={"category": "connector"})
            stop_event.wait(CHECK_INTERVAL_SECONDS)

    threading.Thread(target=loop, name="pramaan-scheduler", daemon=True).start()
    return stop_event.set
