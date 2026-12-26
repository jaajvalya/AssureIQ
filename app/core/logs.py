"""Application logs: a rotating JSON file for everything, and a database table for what matters."""

from __future__ import annotations

import json
import logging
import sqlite3
import sys
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler
from pathlib import Path
from queue import SimpleQueue
from typing import Any, Callable

from app.db.connection import get_conn

logger = logging.getLogger("pramaan")

# Username of the person behind the request being handled, for log entries only.
current_user: ContextVar[str] = ContextVar("current_user", default="")
current_ip: ContextVar[str] = ContextVar("current_ip", default="")

LOG_FIELDS = ("category", "request_id", "method", "path", "status_code", "duration_ms", "username", "ip_address")
MAX_MESSAGE_LENGTH = 4000


def _entry(record: logging.LogRecord) -> dict[str, Any]:
    message = record.getMessage()
    if record.exc_text:
        message = f"{message}\n{record.exc_text}"
    return {
        "created_at": datetime.fromtimestamp(record.created, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "level": record.levelname,
        "message": message[:MAX_MESSAGE_LENGTH],
        **{name: getattr(record, name, None) for name in LOG_FIELDS},
    }


class JsonLineFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({k: v for k, v in _entry(record).items() if v is not None})


class DatabaseLogHandler(logging.Handler):
    """Stores log entries in app_logs, leaving out signed-out page loads."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not getattr(record, "routine", False) and super().filter(record)

    def emit(self, record: logging.LogRecord) -> None:
        entry = _entry(record)
        entry["category"] = entry["category"] or "server"
        columns = ", ".join(entry)
        try:
            conn = get_conn()
            try:
                conn.execute(
                    f"INSERT INTO app_logs ({columns}) VALUES ({', '.join('?' * len(entry))})", tuple(entry.values())
                )
                conn.commit()
            finally:
                conn.close()
        except sqlite3.Error as err:
            print(f"Could not store a log entry: {err}", file=sys.stderr)


class _ContextQueueHandler(QueueHandler):
    """Formats tracebacks in the calling thread, then hands the record to the writer thread."""

    def prepare(self, record: logging.LogRecord) -> logging.LogRecord:
        if record.exc_info:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        record.username = getattr(record, "username", None) or current_user.get() or None
        record.ip_address = current_ip.get() or None
        record.msg, record.args, record.exc_info = record.getMessage(), None, None
        return record


def start_logging(log_dir: Path) -> Callable[[], None]:
    """Send Attestra's log entries to the console, a file and the database. Returns a stop function."""
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(log_dir / "pramaan.log", maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
    file_handler.setFormatter(JsonLineFormatter())
    console = logging.StreamHandler()
    console.setLevel(logging.ERROR)
    console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))

    queue_handler = _ContextQueueHandler(SimpleQueue())
    listener = QueueListener(queue_handler.queue, file_handler, DatabaseLogHandler(), console, respect_handler_level=True)
    logger.addHandler(queue_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    listener.start()

    def stop() -> None:
        logger.removeHandler(queue_handler)
        logger.propagate = True
        listener.stop()
        file_handler.close()

    return stop


def log_request(method: str, path: str, status: int, duration_ms: float, request_id: str) -> None:
    """Record an API request. Query strings and bodies are left out because they can hold personal data."""
    level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
    username = current_user.get() or None
    viewed = method == "GET" and status < 400
    # Page loads by nobody in particular go to the file only.
    routine = method == "GET" and (status == 401 or (viewed and not username))
    logger.log(level, "%s %s -> %s", method, path, status, extra={
        "category": "view" if viewed else "request", "request_id": request_id, "method": method, "path": path, "status_code": status,
        "duration_ms": round(duration_ms, 1), "username": username, "routine": routine,
    })


def prune_logs(conn: sqlite3.Connection, retention_days: int, last_copied_id: int | None = None) -> int:
    """Delete old entries. With last_copied_id, entries not yet copied elsewhere are kept."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    deleted = conn.execute("DELETE FROM app_logs WHERE created_at < ? AND id <= COALESCE(?, id)", (cutoff, last_copied_id)).rowcount
    conn.commit()
    return deleted
