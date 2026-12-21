#!/usr/bin/env python3
"""Run the Full 15-Scenario Automated UAT Verification Suite (UAT-01..UAT-15).

Exits with status code 0 if all 15 UAT scenarios pass; exits 1 otherwise.

Usage:
    python3 scripts/run_uat.py
    python3 scripts/run_uat.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.crypto import utc_now_iso
from app.db.connection import get_conn, set_db_path
from app.seed import seed_database
from app.services.uat_service import run_uat_verification_suite


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute AssureIQ 15-scenario automated UAT verification suite.")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.db:
        set_db_path(args.db)
    seed_database(force=False)

    conn = get_conn()
    try:
        scenarios = run_uat_verification_suite(conn)
    finally:
        conn.close()

    passed = sum(1 for s in scenarios if s["passed"])
    payload = {
        "total": len(scenarios),
        "passed": passed,
        "failed": len(scenarios) - passed,
        "verified_at": utc_now_iso(),
        "results": scenarios,
    }

    if args.as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"[AssureIQ UAT Suite] {payload['passed']}/{payload['total']} scenarios PASSED ({payload['verified_at']})")
        print("-" * 88)
        for item in scenarios:
            badge = "PASS" if item["passed"] else "FAIL"
            print(f"  [{badge}] {item['id']} | {item['name']} — {item['detail']}")
        print("-" * 88)

    return 0 if passed == len(scenarios) else 1


if __name__ == "__main__":
    raise SystemExit(main())
