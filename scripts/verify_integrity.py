#!/usr/bin/env python3
"""Verify Cryptographic Integrity of M15 Hash-Chained Audit Log & M07 WORM Evidence Store.

Exits with status code 0 if both checks pass; exits 1 if any tampering is detected.

Usage:
    python3 scripts/verify_integrity.py
    python3 scripts/verify_integrity.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.db.audit_log import verify_audit_chain
from app.db.connection import get_conn, get_db_path, set_db_path
from app.seed import seed_database
from app.services.evidence_service import verify_all_evidence


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify Attestra audit hash-chain & WORM evidence SHA-256 integrity.")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON output")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.db:
        set_db_path(args.db)
    seed_database(force=False)

    conn = get_conn()
    try:
        audit_chain = verify_audit_chain(conn)
        evidence_check = verify_all_evidence(conn, include_files=True)
    finally:
        conn.close()

    all_ok = bool(audit_chain["verified"] and evidence_check["verified"])
    report = {
        "database": str(get_db_path()),
        "status": "VERIFIED" if all_ok else "TAMPER_DETECTED",
        "audit_chain": audit_chain,
        "evidence_integrity": evidence_check,
    }

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[Attestra Integrity Check] Database: {report['database']}")
        print(f"  M15 Audit Hash Chain : {'PASS' if audit_chain['verified'] else 'FAIL'} ({audit_chain['total_entries']} entries)")
        tampered_cnt = len(evidence_check["tampered_ids"])
        print(
            f"  M07 Evidence SHA-256 : {'PASS' if evidence_check['verified'] else 'FAIL'} "
            f"({evidence_check['total_items'] - tampered_cnt}/{evidence_check['total_items']} verified, {tampered_cnt} tampered)"
        )
        print(f"  Overall Status       : {report['status']}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
