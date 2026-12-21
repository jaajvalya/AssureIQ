"""Shared Test Base Classes with Isolated Temporary SQLite DB & Ephemeral HTTP Server."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app.api.http_server import create_server
from app.config import SETTINGS, Settings
from app.db.connection import get_conn, set_db_path
from app.seed import seed_database


class ComplianceTestCase(unittest.TestCase):
    """Provides a clean, freshly seeded isolated SQLite database per test."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_file = Path(self._tmp.name) / "test_assureiq.db"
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

    def request_json(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        role: str = "compliance",
    ) -> tuple[int, dict[str, Any]]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"X-AssureIQ-Role": role}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            raw = err.read().decode("utf-8")
            return err.code, json.loads(raw) if raw else {}

    def request_raw(self, path: str, role: str = "compliance") -> tuple[int, bytes, str]:
        req = Request(f"{self.base_url}{path}", headers={"X-AssureIQ-Role": role}, method="GET")
        with urlopen(req, timeout=5) as resp:
            return resp.status, resp.read(), resp.headers.get("Content-Type", "")
