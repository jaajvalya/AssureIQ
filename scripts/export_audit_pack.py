#!/usr/bin/env python3
"""Export a Tamper-Evident M13 Audit Pack (ZIP or JSON) from the CLI.

Usage:
    python3 scripts/export_audit_pack.py --period 2026-Q4 --format zip --output data/audit_pack_2026_Q4.zip
    python3 scripts/export_audit_pack.py --period 2026-Q4 --format json --output data/audit_pack_2026_Q4.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import SETTINGS
from app.db.connection import get_conn, set_db_path
from app.seed import seed_database
from app.services.assurance_service import build_audit_pack_dict, build_audit_pack_zip


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export AssureIQ M13 Tamper-Evident Audit Pack.")
    parser.add_argument("--period", default="2026-Q4", help="Audit period label (default: 2026-Q4)")
    parser.add_argument("--scope", default="Enterprise Data Platform (A01-A10)", help="Audit scope label")
    parser.add_argument("--format", choices=("zip", "json"), default="zip", dest="fmt", help="Output format")
    parser.add_argument("--output", type=Path, default=None, help="Output file path")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.db:
        set_db_path(args.db)
    seed_database(force=False)

    ext = "zip" if args.fmt == "zip" else "json"
    out_path = args.output or (SETTINGS.data_dir / f"AssureIQ_Audit_Pack_{args.period}.{ext}")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_conn()
    try:
        if args.fmt == "zip":
            payload = build_audit_pack_zip(conn, period=args.period, scope=args.scope)
            out_path.write_bytes(payload)
            size = len(payload)
        else:
            pack = build_audit_pack_dict(conn, period=args.period, scope=args.scope)
            text = json.dumps(pack, indent=2, default=str)
            out_path.write_text(text, encoding="utf-8")
            size = len(text.encode("utf-8"))
    finally:
        conn.close()

    print(f"[AssureIQ Audit Pack] Exported {args.fmt.upper()} ({size:,} bytes) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
