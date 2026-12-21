#!/usr/bin/env python3
"""Start the AssureIQ Enterprise HTTP Server with CLI overrides.

Usage:
    python3 scripts/start_server.py --host 127.0.0.1 --port 8787
    python3 scripts/start_server.py --reseed --quiet
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api.http_server import run_server
from app.config import SETTINGS
from app.db.connection import set_db_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start the AssureIQ EDP Compliance Platform HTTP server.")
    parser.add_argument("--host", default=SETTINGS.host, help=f"Bind host (default: {SETTINGS.host})")
    parser.add_argument("--port", type=int, default=SETTINGS.port, help=f"Bind port (default: {SETTINGS.port})")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    parser.add_argument("--reseed", action="store_true", help="Force-reset and reseed the database before startup")
    parser.add_argument("--quiet", action="store_true", help="Suppress HTTP request access logs")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.db:
        set_db_path(args.db)
    run_server(host=args.host, port=args.port, reseed=args.reseed, quiet=args.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
