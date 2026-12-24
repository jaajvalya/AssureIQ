"""Shared Test Base Classes with Isolated Temporary SQLite DB & Ephemeral HTTP Server."""

from __future__ import annotations

import json
import logging
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app.api.http_server import create_server
from app.api.routes.auth_routes import SESSION_COOKIE
from app.config import SETTINGS, Settings
from app.db.connection import get_conn, set_db_path
from app.core.passwords import hash_password
from app.seed import seed_database
from app.services.auth_service import create_session

# Refused requests are logged as warnings; keep them out of the test output.
logging.getLogger("pramaan").addHandler(logging.NullHandler())

TEST_PASSWORD = "Test-only-passphrase-1"
_TEST_PASSWORD_HASH = hash_password(TEST_PASSWORD)  # Hashed once because hashing is slow by design.

# One seeded user per role.
ROLE_USERS = {
    "compliance": "USR-002",
    "executive": "USR-001",
    "owner": "USR-003",
    "dpo": "USR-004",
    "auditor": "USR-005",
    "admin": "USR-ADMIN",
}


class ComplianceTestCase(unittest.TestCase):
    """Provides a clean, freshly seeded isolated SQLite database per test."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_file = Path(self._tmp.name) / "test_pramaan.db"
        set_db_path(self.db_file)
        seed_database(force=True)
        self.conn = get_conn()

    def tearDown(self) -> None:
        self.conn.close()
        self._tmp.cleanup()


class HttpApiTestCase(ComplianceTestCase):
    """Spins up a real ThreadingHTTPServer bound to an ephemeral localhost port."""

    def setUp(self) -> None:
        super().setUp()
        test_settings = Settings(
            repo_root=SETTINGS.repo_root,
            data_dir=Path(self._tmp.name),
            db_path=self.db_file,
            static_dir=SETTINGS.static_dir,
            host="127.0.0.1",
            port=0,
            quiet_logs=True,
        )
        self.conn.executemany(
            "INSERT INTO auth_credentials (user_id, password_hash, must_change_password, password_changed_at) "
            "VALUES (?, ?, 0, '2026-01-01T00:00:00Z')",
            [(user_id, _TEST_PASSWORD_HASH) for user_id in ROLE_USERS.values()],
        )
        self.sessions = {role: create_session(self.conn, user_id) for role, user_id in ROLE_USERS.items()}
        self.conn.commit()
        self.httpd = create_server(host="127.0.0.1", port=0, settings=test_settings, reseed=False)
        self.port = self.httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._thread.join(timeout=3)
        super().tearDown()

    def auth_headers(self, role: str | None) -> dict[str, str]:
        """Session cookie for a seeded user with this role, or no headers when role is None."""
        return {"Cookie": f"{SESSION_COOKIE}={self.sessions[role]}"} if role else {}

    def request_json(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        role: str | None = "compliance",
    ) -> tuple[int, dict[str, Any]]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = self.auth_headers(role)
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            raw = err.read().decode("utf-8")
            return err.code, json.loads(raw) if raw else {}

    def request_raw(self, path: str, role: str | None = "compliance") -> tuple[int, bytes, str]:
        req = Request(f"{self.base_url}{path}", headers=self.auth_headers(role), method="GET")
        with urlopen(req, timeout=5) as resp:
            return resp.status, resp.read(), resp.headers.get("Content-Type", "")
