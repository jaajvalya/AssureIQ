"""Regression tests: cross-site writes, request validation, audit-chain concurrency & safe rendering."""

from __future__ import annotations

import http.client
import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from app.config import SETTINGS
from app.db.audit_log import verify_audit_chain
from tests.base import HttpApiTestCase

JSON_HEADERS = {"Content-Type": "application/json"}


class RequestSecurityTestCase(HttpApiTestCase):
    def send(
        self, method: str, path: str, raw: bytes | None = None, headers: dict[str, str] | None = None
    ) -> tuple[int, dict[str, Any], dict[str, str]]:
        """Send exact bytes and headers as a signed-in user, bypassing the defaults of request_json."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, raw, {**self.auth_headers("compliance"), **(headers or {})})
            resp = conn.getresponse()
            payload = resp.read()
            is_json = "json" in (resp.getheader("Content-Type") or "")
            return resp.status, json.loads(payload) if is_json else {}, dict(resp.getheaders())
        finally:
            conn.close()

    def count(self, table: str) -> int:
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


class TestCrossSiteProtection(RequestSecurityTestCase):
    BODY = json.dumps({"title": "Cross-site issue"}).encode()

    def test_foreign_origin_write_is_rejected(self) -> None:
        before = self.count("issues")
        for origin in ("https://evil.example", "null", "http://[bad", f"http://127.0.0.1:{self.port + 1}"):
            with self.subTest(origin=origin):
                st, _, _ = self.send("POST", "/api/issues", self.BODY, {**JSON_HEADERS, "Origin": origin})
                self.assertEqual(st, 403)
        self.assertEqual(self.count("issues"), before)

    def test_non_json_write_is_rejected(self) -> None:
        before = self.count("issues")
        for ctype in ("text/plain", "application/x-www-form-urlencoded"):
            with self.subTest(content_type=ctype):
                st, _, _ = self.send("POST", "/api/issues", self.BODY, {"Content-Type": ctype})
                self.assertEqual(st, 415)
        self.assertEqual(self.count("issues"), before)

    def test_unknown_host_is_rejected_for_reads_and_writes(self) -> None:
        st, _, _ = self.send("GET", "/api/dashboard", None, {"Host": "rebind.evil.example"})
        self.assertEqual(st, 403)
        st, _, _ = self.send("POST", "/api/issues", self.BODY, {**JSON_HEADERS, "Host": "rebind.evil.example"})
        self.assertEqual(st, 403)

    def test_same_origin_write_is_accepted(self) -> None:
        for host in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"):
            with self.subTest(host=host):
                headers = {**JSON_HEADERS, "Host": host, "Origin": f"http://{host}"}
                st, _, _ = self.send("POST", "/api/issues", self.BODY, headers)
                self.assertEqual(st, 201)


class TestRequestValidation(RequestSecurityTestCase):
    def test_malformed_bodies_return_400(self) -> None:
        for raw in (b"{bad", b"[1]", b'"text"', b"\xff\xfe"):
            with self.subTest(raw=raw):
                st, res, _ = self.send("POST", "/api/issues", raw, JSON_HEADERS)
                self.assertEqual(st, 400)
                self.assertIn("error", res)

    def test_bad_content_length_and_oversized_body(self) -> None:
        for length, expected in (("abc", 400), ("-5", 400), ("9" * 5000, 400), (str(10**9), 413)):
            with self.subTest(length=length):
                st, _, _ = self.send("POST", "/api/issues", b"", {**JSON_HEADERS, "Content-Length": length})
                self.assertEqual(st, expected)

    def test_wrong_field_types_and_values_return_400(self) -> None:
        exc = {"scope": "s", "justification": "j", "compensating_controls": "c"}
        cases = [
            ("/api/issues", {"title": 5}),
            ("/api/issues", {"title": "t", "severity": "apocalyptic"}),
            ("/api/issues", {"title": "t", "due_date": "next week"}),
            ("/api/issues", {"title": "t", "due_date": "2026-13-45"}),
            ("/api/exceptions", {**exc, "expiry_date": "<img src=x onerror=alert(1)>"}),
            ("/api/obligations", {"title": "t", "obligation_type": "zz"}),
            ("/api/obligations", {"title": "t", "effective_date": "soon"}),
            ("/api/obligations/bulk-import", {"records": ["not an object"]}),
            ("/api/evidence", {"title": "t", "retention_days": "abc"}),
            ("/api/evidence", {"title": "t", "retention_days": -1}),
            ("/api/incidents", {"title": "t", "affected_records_est": "<b>many</b>"}),
            ("/api/incidents", {"title": "t", "personal_data_breach": "false"}),
            ("/api/controls", {"title": "t", "obligation_ids": [{"id": 1}]}),
            ("/api/policies/evaluate", {"policy_id": "POL-003", "dq_score": "high"}),
            ("/api/admin/users", {"full_name": "x", "email": "x@x.io", "group_ids": "GRP"}),
            ("/api/admin/users", {"full_name": "x", "email": "x@x.io", "role_id": "ROL-NOPE"}),
        ]
        for path, body in cases:
            with self.subTest(path=path, body=body):
                role = "admin" if path.startswith("/api/admin") else "compliance"
                st, res = self.request_json("POST", path, body, role=role)
                self.assertEqual(st, 400, res)
                self.assertNotIn("constraint", res["error"].lower())

    def test_duplicate_id_returns_409(self) -> None:
        st, _ = self.request_json("POST", "/api/obligations", {"title": "t", "id": "OBL-002"})
        self.assertEqual(st, 409)

    def test_valid_dates_are_accepted(self) -> None:
        for due in ("2027-01-31", "2027-01-31T10:00:00Z", "", None):
            with self.subTest(due=due):
                st, _ = self.request_json("POST", "/api/issues", {"title": "t", "due_date": due})
                self.assertEqual(st, 201)

    def test_bulk_import_never_overwrites_existing_obligations(self) -> None:
        before = tuple(self.conn.execute("SELECT * FROM obligations WHERE id = 'OBL-001'").fetchone())
        maps = self.count("control_obligation_map")
        st, res = self.request_json("POST", "/api/obligations/bulk-import", {"records": [
            {"id": "OBL-001", "title": "Overwritten"},
            {"title": "Bad type", "obligation_type": "zz"},
            {"title": "Bad date", "effective_date": "soon"},
            {"title": "Good row"},
        ]})
        self.assertEqual(st, 201)
        self.assertEqual(res["imported_count"], 1)
        self.assertEqual([r["row"] for r in res["rejected"]], ["1", "2", "3"])
        self.assertEqual(tuple(self.conn.execute("SELECT * FROM obligations WHERE id = 'OBL-001'").fetchone()), before)
        self.assertEqual(self.count("control_obligation_map"), maps)

    def test_download_filename_cannot_inject_headers(self) -> None:
        st, _, headers = self.send("GET", "/api/assurance/audit-pack?format=zip&period=x%0d%0aX-Injected:%20yes")
        self.assertEqual(st, 200)
        self.assertNotIn("X-Injected", headers)
        self.assertRegex(headers["Content-Disposition"], r'^attachment; filename="[\w.-]+\.zip"$')

    def test_unexpected_errors_do_not_leak_details(self) -> None:
        def explode(_ctx: Any) -> None:
            raise RuntimeError("secret internal detail")

        self.httpd.RequestHandlerClass.api_router.add("GET", "/api/explode", explode)
        with self.assertLogs("pramaan", level="ERROR") as logs:
            st, res, _ = self.send("GET", "/api/explode")
        self.assertEqual(st, 500)
        self.assertNotIn("secret", json.dumps(res))
        self.assertIn("secret internal detail", "\n".join(logs.output))


class TestAuditChainConcurrency(RequestSecurityTestCase):
    def test_parallel_writes_keep_one_unbroken_chain(self) -> None:
        before = self.count("audit_log")

        def write(_n: int) -> int:
            return self.send("POST", "/api/evidence/EVD-001/verify", b"{}", JSON_HEADERS)[0]

        with ThreadPoolExecutor(max_workers=12) as pool:
            statuses = list(pool.map(write, range(96)))
        self.assertEqual(set(statuses), {200})
        self.assertEqual(self.count("audit_log"), before + 96)
        self.assertEqual(verify_audit_chain(self.conn)["broken_sequences"], [])


class TestBrowserSafety(RequestSecurityTestCase):
    def test_pages_send_content_security_policy(self) -> None:
        st, _, headers = self.send("GET", "/")
        self.assertEqual(st, 200)
        csp = headers.get("Content-Security-Policy", "")
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("'unsafe-inline'", csp.split("script-src")[1].split(";")[0])
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")

    def test_date_helpers_escape_unparseable_values(self) -> None:
        src = (SETTINGS.static_dir / "js/core/formatters.js").read_text(encoding="utf-8")
        for name in ("fmtDate", "fmtDateTime"):
            body = re.search(rf"export function {name}\(iso\) \{{(.*?)\n\}}", src, re.S)
            self.assertIsNotNone(body)
            self.assertNotRegex(body.group(1), r"return iso;")

    def test_ui_only_sends_control_test_results_the_api_accepts(self) -> None:
        js_dir = SETTINGS.static_dir / "js"
        callers = [p for p in js_dir.rglob("*.js") if "/run-test" in p.read_text(encoding="utf-8")]
        self.assertEqual([p.name for p in callers], ["control_test_modal.js"])
        options = re.findall(r'<option value="(effective|warning|deficient|pass|fail)"', callers[0].read_text(encoding="utf-8"))
        self.assertEqual(options, ["effective", "warning", "deficient"])
        for result in options:
            with self.subTest(result=result):
                st, _ = self.request_json(
                    "POST", "/api/controls/CTL-GOV-01/run-test",
                    {"test_type": "separate", "result": result, "summary": "Charter reviewed."},
                )
                self.assertEqual(st, 201)
