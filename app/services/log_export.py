"""Copies all data and logs to MongoDB in the background.

Everything is written to the local database first, so nothing is lost while MongoDB is unreachable
and no user waits for it. A saved position per log lets the copy carry on where it stopped. Log
records are only ever added to MongoDB, never changed or deleted; data_mirror handles the rest.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Iterator

from app.core.crypto import sha256_hex, utc_now_iso
from app.db.connection import get_conn
from app.services.data_mirror import copy_data, pending_changes, stop_tracking

logger = logging.getLogger("pramaan")

BATCH_SIZE = 500
CHECK_SECONDS = 5
RETRY_SECONDS = 30
DUPLICATE_KEY = 11000

# user_log: what each person did. api_log: every request. app_log: server and connector messages.
LOG_COLLECTIONS = ("user_log", "api_log", "app_log", "audit_log", "gate_decisions", "connector_runs")


@dataclass(frozen=True)
class Stream:
    """A local log table, read in the order it was written."""

    name: str
    table: str
    where: str = "1 = 1"


STREAMS = (
    Stream("app_logs", "app_logs"),
    Stream("audit_log", "audit_log"),
    Stream("gate_decisions", "gate_decisions"),
    # Runs change until they finish, so stop before the first one still running.
    Stream(
        "connector_runs", "connector_runs",
        "rowid < COALESCE((SELECT MIN(rowid) FROM connector_runs WHERE status = 'running'), 9223372036854775807)",
    ),
)


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _document(stream: Stream, row: dict[str, Any]) -> tuple[list[str], str, dict[str, Any]]:
    """Return the collections, the record's own key and the document to store."""
    key = str(row.pop("_position"))
    collections = [stream.name]
    if stream.name == "app_logs":
        # The entry number gives the order within one second.
        doc = {"time": _time(row.pop("created_at")), "entry": row.pop("id"), "type": row.pop("category"), **row}
        collections = ["api_log"] if doc["type"] in ("request", "view") else []
        if row["username"] or doc["type"] == "auth":
            collections.append("user_log")
        collections = collections or ["app_log"]
    elif stream.name == "audit_log":
        before, after = row.pop("before_json"), row.pop("after_json")
        doc = {
            "time": _time(row.pop("timestamp")), **row,
            "before": json.loads(before) if before else None, "after": json.loads(after) if after else None,
        }
    elif stream.name == "gate_decisions":
        key = f"{row['id']}:{row['timestamp']}"  # Sample decisions reuse their numbers after a reset.
        doc = {"time": _time(row.pop("timestamp")), "decision_id": row.pop("id"), **row, "is_dry_run": bool(row["is_dry_run"])}
    else:
        finished = row.pop("finished_at")
        doc = {"time": _time(row.pop("started_at")), "run_id": row.pop("id"), "finished_at": _time(finished) if finished else None, **row}
    return collections, key, {name: value for name, value in doc.items() if value is not None}


def _position(conn: sqlite3.Connection, stream: str) -> int:
    row = conn.execute("SELECT position FROM log_export_positions WHERE stream = ?", (stream,)).fetchone()
    return row["position"] if row else 0


def _installation_id(conn: sqlite3.Connection) -> str:
    """Identifies this Attestra, so several can share one MongoDB database."""
    conn.execute("INSERT OR IGNORE INTO platform_settings (key, value) VALUES ('installation_id', ?)", (uuid.uuid4().hex[:12],))
    conn.commit()
    return conn.execute("SELECT value FROM platform_settings WHERE key = 'installation_id'").fetchone()["value"]


def _check_target(conn: sqlite3.Connection, uri: str, database_name: str) -> None:
    """Start the copy from the beginning when it points somewhere new."""
    target = sha256_hex(f"{uri.rpartition('@')[2]}|{database_name}")[:16]  # Without the username and password.
    row = conn.execute("SELECT value FROM platform_settings WHERE key = 'export_target'").fetchone()
    if not row or row["value"] != target:
        conn.execute("DELETE FROM log_export_positions")
        conn.execute("INSERT OR REPLACE INTO platform_settings (key, value) VALUES ('export_target', ?)", (target,))
        conn.commit()


def _batches(conn: sqlite3.Connection, stream: Stream) -> Iterator[list[dict[str, Any]]]:
    while True:
        rows = conn.execute(
            f"SELECT rowid AS _position, * FROM {stream.table} WHERE rowid > ? AND {stream.where} ORDER BY rowid LIMIT ?",
            (_position(conn, stream.name), BATCH_SIZE),
        ).fetchall()
        if not rows:
            return
        yield [dict(r) for r in rows]


def _insert(collection: Any, documents: list[dict[str, Any]]) -> None:
    """Add documents, ignoring any that arrived before an interruption."""
    try:
        collection.insert_many(documents, ordered=False)
    except Exception as err:
        details = getattr(err, "details", None) or {}
        errors = details.get("writeErrors") or []
        if not errors or details.get("writeConcernErrors") or any(e.get("code") != DUPLICATE_KEY for e in errors):
            raise


def copy_new_entries(conn: sqlite3.Connection, database: Any) -> int:
    """Copy every log entry not yet in MongoDB. Returns how many were copied."""
    installation = _installation_id(conn)
    copied = 0
    for stream in STREAMS:
        for rows in _batches(conn, stream):
            last = rows[-1]["_position"]
            groups: dict[str, list[dict[str, Any]]] = {}
            for row in rows:
                collections, key, doc = _document(stream, row)
                for collection in collections:
                    groups.setdefault(collection, []).append({"_id": f"{installation}:{stream.name}:{key}", "installation": installation, **doc})
            for collection, documents in groups.items():
                _insert(database[collection], documents)
            conn.execute(
                "INSERT INTO log_export_positions (stream, position) VALUES (?, ?) ON CONFLICT(stream) DO UPDATE SET position = excluded.position",
                (stream.name, last),
            )
            conn.commit()
            copied += len(rows)
    return copied


def _explain(err: Exception) -> str:
    """Describe a failure without the driver's own text, which can include parts of the address."""
    kind, code = type(err).__name__, getattr(err, "code", None)
    if isinstance(err, ImportError):
        return "The MongoDB driver is not installed. Run: make setup"
    if code == 18 or (code == 8000 and "auth" in str(err).lower()):  # Atlas uses 8000 for several problems.
        return "MongoDB refused the username or password in PRAMAAN_MONGODB_URI"
    if code == 13:
        return "The MongoDB user is not allowed to write to this database"
    if kind in ("InvalidURI", "ConfigurationError", "InvalidName", "ValueError"):
        return "PRAMAAN_MONGODB_URI or PRAMAAN_MONGODB_DATABASE is not valid"
    if kind in ("ServerSelectionTimeoutError", "AutoReconnect", "NetworkTimeout", "ConnectionFailure", "NotPrimaryError"):
        return "MongoDB cannot be reached"
    return f"Copying to MongoDB failed ({kind})"


class LogExporter:
    """Runs the copy in a background thread and remembers how it is going."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._status: dict[str, Any] = {"state": "off", "message": "", "database": "", "last_success_at": None}

    def _set(self, **changes: Any) -> None:
        with self._lock:
            self._status.update(changes)

    def status(self, conn: sqlite3.Connection) -> dict[str, Any]:
        with self._lock:
            status = dict(self._status)
        status["waiting"] = 0 if status["state"] == "off" else pending_changes(conn) + sum(
            conn.execute(f"SELECT COUNT(*) FROM {s.table} WHERE rowid > ? AND {s.where}", (_position(conn, s.name),)).fetchone()[0]
            for s in STREAMS
        )
        return status

    def start(self, uri: str, database_name: str) -> Callable[[], None]:
        """Start copying if an address is set. Returns a stop function."""
        if not uri:
            conn = get_conn()
            try:
                stop_tracking(conn)
            finally:
                conn.close()
            return lambda: None
        stop_event = threading.Event()
        self._set(state="connecting", message="", database=database_name)

        def loop() -> None:
            client: Any = None
            while not stop_event.is_set():
                wait = CHECK_SECONDS
                try:
                    if client is None:
                        client = _connect(uri)
                        for name in LOG_COLLECTIONS:
                            client[database_name][name].create_index([("time", -1)])
                        client[database_name]["user_log"].create_index([("username", 1), ("time", -1)])
                    conn = get_conn()
                    try:
                        _check_target(conn, uri, database_name)
                        copy_data(conn, client[database_name], _installation_id(conn))
                        copy_new_entries(conn, client[database_name])
                    finally:
                        conn.close()
                    if self._status["state"] != "ok":
                        logger.info("Data and logs are being copied to MongoDB", extra={"category": "server"})
                    self._set(state="ok", message="", last_success_at=utc_now_iso())
                except Exception as err:  # Whatever goes wrong, keep trying: the entries stay in the local database.
                    message = _explain(err)
                    if self._status["message"] != message:
                        logger.error("%s. Everything is kept here and copied later.", message, extra={"category": "server"})
                    self._set(state="error", message=message)
                    if client is not None:
                        client.close()
                        client = None
                    wait = RETRY_SECONDS
                stop_event.wait(wait)
            if client is not None:
                client.close()

        thread = threading.Thread(target=loop, name="pramaan-log-export", daemon=True)
        thread.start()

        def stop() -> None:
            stop_event.set()
            thread.join(timeout=10)
            self._set(state="off", message="")

        return stop


def _connect(uri: str) -> Any:
    from pymongo import MongoClient  # Only needed when MongoDB is used.

    return MongoClient(uri, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000, socketTimeoutMS=20000, appname="Attestra")


def last_copied_log_id(conn: sqlite3.Connection) -> int:
    return _position(conn, "app_logs")


EXPORTER = LogExporter()
