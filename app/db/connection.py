"""SQLite connection management, WAL configuration, and row-mapping utilities."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from app.config import SETTINGS

_ACTIVE_DB_PATH: Path = SETTINGS.db_path


def get_db_path() -> Path:
    return _ACTIVE_DB_PATH


def set_db_path(path: Path) -> None:
    global _ACTIVE_DB_PATH
    _ACTIVE_DB_PATH = Path(path)


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else _ACTIVE_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def rows_to_list(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]
