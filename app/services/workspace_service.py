"""Workspace name and whether it holds sample data."""

from __future__ import annotations

import sqlite3
from typing import Any


def get_workspace(conn: sqlite3.Connection) -> dict[str, Any]:
    settings = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM platform_settings").fetchall()}
    return {
        "initialized": settings.get("initialized") == "1",
        "name": settings.get("workspace_name", ""),
        "sample_data": settings.get("sample_data") == "1",
    }


def save_workspace(conn: sqlite3.Connection, name: str, sample_data: bool) -> None:
    conn.executemany(
        "INSERT INTO platform_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        [("initialized", "1"), ("workspace_name", name), ("sample_data", "1" if sample_data else "0")],
    )
