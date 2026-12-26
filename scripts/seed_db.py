#!/usr/bin/env python3
"""Initialize and Seed the Attestra SQLite Database.

Usage:
    python3 scripts/seed_db.py
    python3 scripts/seed_db.py --force    # reset to the sample data
    python3 scripts/seed_db.py --empty    # remove all GRC records, keep users and settings
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.db.connection import get_conn, get_db_path, set_db_path
from app.seed import empty_workspace, seed_database


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize schema and seed Attestra enterprise dataset.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--force", action="store_true", help="Wipe all records and load the sample data again")
    mode.add_argument("--empty", action="store_true", help="Delete all GRC records, keeping users, roles and settings")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.db:
        set_db_path(args.db)

    seeded = False
    if args.empty:
        empty_workspace()
    else:
        seeded = seed_database(force=args.force)
    conn = get_conn()
    try:
        counts = {
            "obligations": conn.execute("SELECT COUNT(*) AS c FROM obligations").fetchone()["c"],
            "controls": conn.execute("SELECT COUNT(*) AS c FROM controls").fetchone()["c"],
            "policies": conn.execute("SELECT COUNT(*) AS c FROM policies").fetchone()["c"],
            "assets": conn.execute("SELECT COUNT(*) AS c FROM assets").fetchone()["c"],
            "edp_elements": conn.execute("SELECT COUNT(*) AS c FROM edp_area_elements").fetchone()["c"],
            "evidence": conn.execute("SELECT COUNT(*) AS c FROM evidence").fetchone()["c"],
            "audit_log": conn.execute("SELECT COUNT(*) AS c FROM audit_log").fetchone()["c"],
        }
    finally:
        conn.close()

    action = "Emptied" if args.empty else "Reseeded" if (seeded and args.force) else ("Seeded" if seeded else "Verified existing")
    print(f"[Attestra] {action} database at: {get_db_path()}")
    print("           " + " | ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
