"""Keeps a copy of every data, setup and settings table in MongoDB, one collection per table.

Database triggers note which rows change, in the same transaction as the change itself. The export
thread then copies those rows, or removes the ones that were deleted. Password hashes and sign-in
sessions are never copied.
"""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from typing import Any, Iterator

BATCH_SIZE = 500
FILE_BATCH_SIZE = 5  # Rows holding whole files are sent a few at a time.

# Logs are copied by log_export. The rest is either secret or only bookkeeping.
NOT_MIRRORED = frozenset({
    "app_logs", "audit_log", "gate_decisions", "connector_runs", "log_export_positions", "mirror_changes",
    "auth_credentials", "auth_sessions", "auth_login_attempts",
})


def mirrored_tables(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Map each mirrored table to its key columns. New tables are included automatically."""
    names = [r["name"] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()]
    return {
        name: [c["name"] for c in sorted(conn.execute(f"PRAGMA table_info({name})").fetchall(), key=lambda c: c["pk"]) if c["pk"]]
        for name in names if name not in NOT_MIRRORED
    }


def start_tracking(conn: sqlite3.Connection) -> None:
    """Add the triggers. A table without them may have changed unseen, so it is copied in full again."""
    existing = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'").fetchall()}
    for table, key in mirrored_tables(conn).items():
        if {f"mirror_{table}_{event}" for event in ("insert", "update", "delete")} <= existing:
            continue
        new, old = (f"json_array({', '.join(f'{side}.{c}' for c in key)})" for side in ("NEW", "OLD"))
        note = f"INSERT INTO mirror_changes (table_name, row_key) SELECT '{table}',"
        conn.execute(f"CREATE TRIGGER IF NOT EXISTS mirror_{table}_insert AFTER INSERT ON {table} BEGIN {note} {new}; END")
        conn.execute(
            f"CREATE TRIGGER IF NOT EXISTS mirror_{table}_update AFTER UPDATE ON {table} "
            f"BEGIN {note} {new}; {note} {old} WHERE {old} <> {new}; END"
        )
        conn.execute(f"CREATE TRIGGER IF NOT EXISTS mirror_{table}_delete AFTER DELETE ON {table} BEGIN {note} {old}; END")
        conn.execute("DELETE FROM log_export_positions WHERE stream = ?", (f"data:{table}",))
    conn.commit()


def stop_tracking(conn: sqlite3.Connection) -> None:
    """Remove the triggers when MongoDB is not used, so noted changes do not pile up."""
    for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'mirror~_%' ESCAPE '~'").fetchall():
        conn.execute(f"DROP TRIGGER {row['name']}")
    conn.execute("DELETE FROM mirror_changes")
    conn.execute("DELETE FROM log_export_positions WHERE stream LIKE 'data:%'")
    conn.commit()


def pending_changes(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM mirror_changes").fetchone()[0]


def _document_id(installation: str, key: list[Any]) -> str:
    return f"{installation}:{key[0] if len(key) == 1 else json.dumps(key)}"


def _write(collection: Any, upserts: list[dict[str, Any]], deletes: list[str]) -> None:
    from pymongo import DeleteOne, ReplaceOne

    requests = [ReplaceOne({"_id": d["_id"]}, d, upsert=True) for d in upserts] + [DeleteOne({"_id": i}) for i in deletes]
    if requests:
        collection.bulk_write(requests, ordered=False)


def _stored_ids(collection: Any, installation: str) -> set[str]:
    return {d["_id"] for d in collection.find({"installation": installation}, {"_id": 1})}


def _batch_size(conn: sqlite3.Connection, table: str) -> int:
    holds_files = any(c["type"].upper() == "BLOB" for c in conn.execute(f"PRAGMA table_info({table})").fetchall())
    return FILE_BATCH_SIZE if holds_files else BATCH_SIZE


def _all_rows(conn: sqlite3.Connection, table: str) -> Iterator[list[sqlite3.Row]]:
    last, size = 0, _batch_size(conn, table)
    while rows := conn.execute(f"SELECT rowid AS _position, * FROM {table} WHERE rowid > ? ORDER BY rowid LIMIT ?", (last, size)).fetchall():
        yield rows
        last = rows[-1]["_position"]


def _copy_table(conn: sqlite3.Connection, database: Any, installation: str, table: str, key: list[str]) -> int:
    """Copy a whole table and remove this installation's documents that no longer have a row."""
    stale = _stored_ids(database[table], installation)
    copied = 0
    for rows in _all_rows(conn, table):
        documents = []
        for row in rows:
            values = dict(row)
            values.pop("_position")
            documents.append({"_id": _document_id(installation, [values[c] for c in key]), "installation": installation, **values})
        _write(database[table], documents, [])
        stale.difference_update(d["_id"] for d in documents)
        copied += len(documents)
    leftover = sorted(stale)
    for i in range(0, len(leftover), BATCH_SIZE):
        _write(database[table], [], leftover[i:i + BATCH_SIZE])
    return copied


def _copy_changes(conn: sqlite3.Connection, database: Any, installation: str, tables: dict[str, list[str]]) -> int:
    copied = 0
    while changes := conn.execute("SELECT * FROM mirror_changes ORDER BY id LIMIT ?", (BATCH_SIZE,)).fetchall():
        keys: dict[str, dict[str, None]] = defaultdict(dict)
        for change in changes:
            keys[change["table_name"]][change["row_key"]] = None
        for table, row_keys in keys.items():
            if table not in tables:
                continue
            where, size, pending = " AND ".join(f"{c} = ?" for c in tables[table]), _batch_size(conn, table), list(row_keys)
            for i in range(0, len(pending), size):
                upserts, deletes = [], []
                for row_key in pending[i:i + size]:
                    key = json.loads(row_key)
                    row = conn.execute(f"SELECT * FROM {table} WHERE {where}", key).fetchone()
                    if row:
                        upserts.append({"_id": _document_id(installation, key), "installation": installation, **dict(row)})
                    else:
                        deletes.append(_document_id(installation, key))
                _write(database[table], upserts, deletes)
        # Anything that changed after this read has a higher number and stays in the queue.
        conn.execute("DELETE FROM mirror_changes WHERE id <= ?", (changes[-1]["id"],))
        conn.commit()
        copied += len(changes)
    return copied


def copy_data(conn: sqlite3.Connection, database: Any, installation: str) -> int:
    """Bring MongoDB up to date with every mirrored table. Returns how many rows or changes were sent."""
    start_tracking(conn)
    tables = mirrored_tables(conn)
    done = {r["stream"] for r in conn.execute("SELECT stream FROM log_export_positions WHERE stream LIKE 'data:%'").fetchall()}
    copied = 0
    for table, key in tables.items():
        if f"data:{table}" not in done:
            copied += _copy_table(conn, database, installation, table, key)
            conn.execute("INSERT OR REPLACE INTO log_export_positions (stream, position) VALUES (?, 1)", (f"data:{table}",))
            conn.commit()
    return copied + _copy_changes(conn, database, installation, tables)
