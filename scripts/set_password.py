#!/usr/bin/env python3
"""Set or reset an Attestra user's sign-in password from the server.

Usage:
    python3 scripts/set_password.py                       # platform admin, prompts for a password
    python3 scripts/set_password.py --username mchen --temporary
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.errors import ValidationError
from app.db.audit_log import append_audit_log
from app.db.connection import get_conn, set_db_path
from app.seed import seed_database
from app.seed.admin_seed import PLATFORM_ADMIN_USERNAME
from app.services.auth_service import set_password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set or reset a user's sign-in password.")
    parser.add_argument("--username", default=PLATFORM_ADMIN_USERNAME)
    parser.add_argument("--temporary", action="store_true", help="Make the user choose a new password at next sign-in")
    parser.add_argument("--stdin", action="store_true", help="Read the password from standard input instead of prompting")
    parser.add_argument("--db", type=Path, default=None, help="Override SQLite database path")
    args = parser.parse_args(argv)
    if args.db:
        set_db_path(args.db)
    seed_database(force=False)

    if args.stdin:
        password = sys.stdin.read().rstrip("\r\n")
    else:
        password = getpass.getpass(f"New password for {args.username}: ")
        if password != getpass.getpass("Repeat the password: "):
            print("Passwords do not match.", file=sys.stderr)
            return 1

    conn = get_conn()
    try:
        user = conn.execute("SELECT id FROM admin_users WHERE username = ?", (args.username,)).fetchone()
        if user is None:
            print(f"No user named '{args.username}'.", file=sys.stderr)
            return 1
        set_password(conn, user["id"], password, must_change=args.temporary)
        append_audit_log(
            conn, "Server operator", "system", "PASSWORD_SET", "user", user["id"], None, {"temporary": args.temporary}
        )
        conn.commit()
    except ValidationError as exc:
        print(exc.message, file=sys.stderr)
        return 1
    finally:
        conn.close()
    print(f"Password set for '{args.username}'. Existing sessions were signed out.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
