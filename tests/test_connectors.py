"""Connector settings, access, sync rules & HTTP client safety. External systems are faked."""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from unittest import TestCase, mock

from app.connectors import http
from app.connectors.clients import CONNECTORS, SourceRecord
from app.connectors.http import ConnectorError
from app.core.errors import ConflictError
from app.services import connector_service as service
from tests.base import ComplianceTestCase, HttpApiTestCase

TOKEN = "fake-token-for-tests"
ACTOR = {"name": "Test Admin", "role": "admin"}
SETTINGS = {
    "databricks": ("https://adb-1.7.azuredatabricks.net", {"catalogs": "prod"}),
    "jira": ("https://acme.atlassian.net", {"email": "grc@acme.com", "jql": "project = GRC"}),
    "confluence": ("https://acme.atlassian.net", {"email": "grc@acme.com", "spaces": "GRC, POLICY"}),
    "sharepoint": ("https://acme.sharepoint.com/sites/GRC", {
        "tenant_id": "acme.onmicrosoft.com", "client_id": "66666666-7777-8888-9999-000000000000", "libraries": "Policies",
    }),
    "github": ("https://github.acme.com/api/v3", {"repositories": "acme/pipelines"}),
}


def jira_issue(key: str = "GRC-1", category: str = "new", **fields: Any) -> dict[str, Any]:
    return {"key": key, "fields": {
        "summary": "Fix sensor gaps", "status": {"name": category, "statusCategory": {"key": category}},
        "assignee": {"displayName": "Sam Lee"}, "priority": {"name": "High"}, "duedate": None,
        "labels": ["CTL-A04-01"], "updated": "2026-12-01", **fields,
    }}


class ConnectorSyncTests(ComplianceTestCase):
    def setUp(self) -> None:
        super().setUp()
        env = {c.token_env: TOKEN for c in CONNECTORS.values()}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def configure(self, connector_id: str, **extra: Any) -> None:
        url, settings = SETTINGS[connector_id]
        service.update_connector(self.conn, ACTOR, connector_id, {"base_url": url, "settings": settings, **extra})

    def sync(self, connector_id: str, answer: Any) -> dict[str, Any]:
        """Run one sync with get_json replaced by answer(url, params)."""
        run_id = service._start_run(self.conn, connector_id, "sync", "manual", ACTOR)
        with mock.patch.object(http, "get_json", side_effect=lambda url, headers, params=None: answer(url, params or {})):
            service.execute_sync(connector_id, run_id)
        return service._run_details(self.conn, run_id)

    def test_databricks_adds_assets_and_keeps_local_owner(self) -> None:
        self.configure("databricks")
        tables = [{"name": "warranty", "full_name": "prod.gold_quality.warranty", "table_type": "MANAGED", "owner": "team-a"}]

        def answer(url: str, params: dict[str, Any]) -> Any:
            if url.endswith("/schemas"):
                return {"schemas": [{"name": "gold_quality"}, {"name": "information_schema"}]}
            if not params.get("page_token"):
                return {"tables": [], "next_page_token": "p2"}  # An empty page can still have a next page.
            return {"tables": tables}

        run = self.sync("databricks", answer)
        self.assertEqual((run["status"], run["records_created"]), ("success", 1), run["message"])
        asset = self.conn.execute("SELECT * FROM assets WHERE source = 'databricks'").fetchone()
        self.assertEqual((asset["owner"], asset["zone"], asset["dq_score"], asset["retention_days"]), ("team-a", "consumption", None, 0))

        tables[0]["owner"] = "team-b"
        self.sync("databricks", answer)
        self.assertEqual(self.conn.execute("SELECT owner FROM assets WHERE id = ?", (asset["id"],)).fetchone()[0], "team-b")
        self.conn.execute("UPDATE assets SET owner = 'Priya Nair' WHERE id = ?", (asset["id"],))
        self.conn.commit()
        tables[0]["owner"] = "team-c"
        self.sync("databricks", answer)
        self.assertEqual(self.conn.execute("SELECT owner FROM assets WHERE id = ?", (asset["id"],)).fetchone()[0], "Priya Nair")

        tables.clear()
        run = self.sync("databricks", answer)
        self.assertEqual(run["records_removed"], 1)
        self.assertIsNotNone(self.conn.execute("SELECT 1 FROM assets WHERE id = ?", (asset["id"],)).fetchone())

    def test_jira_done_needs_retest_and_closure_is_kept(self) -> None:
        self.configure("jira")
        issue = jira_issue()
        answer = lambda url, params: {"issues": [issue]}
        self.assertEqual(self.sync("jira", answer)["status"], "success")
        row = self.conn.execute("SELECT * FROM issues WHERE source = 'Jira GRC-1'").fetchone()
        self.assertEqual(
            (row["status"], row["severity"], row["control_id"], row["platform_area"], row["due_date"]),
            ("open", "high", "CTL-A04-01", "A04", ""),
        )
        issue.update(jira_issue(category="done"))
        self.sync("jira", answer)
        self.assertEqual(self.conn.execute("SELECT status FROM issues WHERE id = ?", (row["id"],)).fetchone()[0], "pending_retest")

        self.conn.execute("UPDATE issues SET status = 'closed', retest_passed = 1 WHERE id = ?", (row["id"],))
        self.conn.commit()
        issue.update(jira_issue(category="done", summary="Renamed in Jira"))
        self.sync("jira", answer)
        after = self.conn.execute("SELECT title, status, retest_passed FROM issues WHERE id = ?", (row["id"],)).fetchone()
        self.assertEqual(tuple(after), ("Renamed in Jira", "closed", 1))

    def test_confluence_paging_stays_on_the_saved_address(self) -> None:
        self.configure("confluence")
        urls = []

        def answer(url: str, params: dict[str, Any]) -> Any:
            urls.append(url)
            if "cursor" in params:
                return {"results": [{"id": 2, "title": "Recall procedure"}], "_links": {}}
            self.assertIn('space in ("GRC","POLICY")', params["cql"])
            return {"results": [{"id": 1, "title": "Policy"}], "_links": {"next": "https://evil.example/x?cursor=abc"}}

        self.assertEqual(self.sync("confluence", answer)["records_read"], 2)
        self.assertEqual(set(urls), {"https://acme.atlassian.net/wiki/rest/api/content/search"})

    def test_sharepoint_signs_in_and_reads_every_page(self) -> None:
        self.configure("sharepoint")
        graph = "https://graph.microsoft.com/v1.0"
        page_two = f"{graph}/drives/d1/root/delta(token='2')"
        old = {"id": "1", "name": "Old name.docx", "file": {}, "lastModifiedDateTime": "2026-11-01T00:00:00Z"}
        pages = {
            f"{graph}/sites/acme.sharepoint.com:/sites/GRC": {"id": "site-1"},
            f"{graph}/sites/site-1/drives": {"value": [{"id": "d1", "name": "Policies"}, {"id": "d2", "name": "Other"}]},
            f"{graph}/drives/d1/root/delta": {"value": [{"id": "f", "name": "Folder", "folder": {}}, old], "@odata.nextLink": page_two},
            page_two: {"value": [
                {**old, "name": "Recall policy.docx", "lastModifiedDateTime": "2026-12-01T00:00:00Z", "webUrl": "https://acme.sharepoint.com/x"},
                {"id": "2", "name": "Gone.docx", "file": {}, "deleted": {}},
            ]},
        }
        with mock.patch.object(http, "post_form", return_value={"access_token": "short-lived"}) as sign_in:
            run = self.sync("sharepoint", lambda url, params: pages[url])
            self.assertEqual((run["status"], run["records_read"]), ("success", 1), run["message"])
            url, form = sign_in.call_args.args
            self.assertEqual(url, "https://login.microsoftonline.com/acme.onmicrosoft.com/oauth2/v2.0/token")
            self.assertEqual((form["client_secret"], form["grant_type"]), (TOKEN, "client_credentials"))
            row = self.conn.execute("SELECT title, status FROM connector_records WHERE connector_id = 'sharepoint'").fetchone()
            self.assertEqual(tuple(row), ("Recall policy.docx", "Modified 2026-12-01"))

            pages[f"{graph}/drives/d1/root/delta"]["@odata.nextLink"] = "https://evil.example/next"
            self.assertIn("unexpected next-page address", self.sync("sharepoint", lambda url, params: pages[url])["message"])
            pages[f"{graph}/sites/site-1/drives"]["value"].pop(0)
            self.assertIn("Library not found: Policies. This site has: Other.", self.sync("sharepoint", lambda url, params: pages[url])["message"])
        with mock.patch.object(http, "post_form", side_effect=ConnectorError("x", 401)):
            self.assertIn("Microsoft refused the sign-in", self.sync("sharepoint", None)["message"])

    def test_github_reads_protection_and_notes_unavailable_alerts(self) -> None:
        self.configure("github")

        def answer(url: str, params: dict[str, Any]) -> Any:
            if url.endswith("/dependabot/alerts"):
                raise ConnectorError("no access", 403)
            if "/branches/" in url:
                return {"protected": True}
            return {"default_branch": "main", "owner": {"login": "acme"}}

        run = self.sync("github", answer)
        self.assertEqual((run["status"], run["records_read"]), ("success", 1))
        self.assertIn("security alerts are turned off", run["message"])

    def test_evidence_is_saved_only_when_content_changes(self) -> None:
        self.configure("jira", control_id="CTL-A04-01")
        issue = jira_issue()
        answer = lambda url, params: {"issues": [issue]}
        count = lambda: self.conn.execute("SELECT COUNT(*) FROM evidence WHERE evidence_type = 'Connector Snapshot'").fetchone()[0]
        self.sync("jira", answer)
        self.sync("jira", answer)
        self.assertEqual(count(), 1)
        issue["fields"]["summary"] = "New title"
        self.sync("jira", answer)
        self.assertEqual(count(), 2)

    def test_failed_sync_changes_nothing(self) -> None:
        self.configure("jira")
        pages = iter([{"issues": [jira_issue()], "nextPageToken": "2"}, {"issues": [{"unexpected": True}]}])
        with self.assertLogs("pramaan", "ERROR"):
            run = self.sync("jira", lambda url, params: next(pages))
        self.assertEqual(run["status"], "failed")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM connector_records").fetchone()[0], 0)

    def test_one_run_at_a_time(self) -> None:
        self.configure("jira")
        service._start_run(self.conn, "jira", "sync", "manual", ACTOR)
        with self.assertRaises(ConflictError):
            service._start_run(self.conn, "jira", "sync", "manual", ACTOR)
        service._start_run(self.conn, "github", "sync", "manual", ACTOR)
        service.close_interrupted_runs(self.conn)
        service._start_run(self.conn, "jira", "sync", "manual", ACTOR)

    def test_schedule_runs_only_configured_and_due_connectors(self) -> None:
        self.configure("jira", schedule_minutes=60)
        service.update_connector(self.conn, ACTOR, "github", {"schedule_minutes": 60})  # No address yet.
        with mock.patch.object(http, "get_json", return_value={"issues": []}):
            service.run_due_syncs()
            service.run_due_syncs()
        runs = self.conn.execute("SELECT connector_id, trigger_type, status FROM connector_runs").fetchall()
        self.assertEqual([tuple(r) for r in runs], [("jira", "schedule", "success")])

    def test_malformed_token_is_not_shown(self) -> None:
        self.configure("jira")
        with mock.patch.dict(os.environ, {"PRAMAAN_JIRA_TOKEN": "secret\npart"}):
            run = service.test_connector(self.conn, ACTOR, "jira")
        self.assertEqual(run["status"], "failed")
        self.assertNotIn("secret", run["message"])


class ConnectorApiTests(HttpApiTestCase):
    def test_only_administrators_have_access(self) -> None:
        for method, path in (("GET", "/api/connectors"), ("GET", "/api/connectors/jira/records"), ("GET", "/api/logs"),
                             ("POST", "/api/connectors/jira/update"), ("POST", "/api/connectors/jira/test"),
                             ("POST", "/api/connectors/jira/sync")):
            body = {} if method == "POST" else None
            for role in ("owner", "executive", "dpo", "auditor"):
                self.assertEqual(self.request_json(method, path, body, role=role)[0], 403, (path, role))
            self.assertEqual(self.request_json(method, path, body, role=None)[0], 401, path)

    def test_settings_are_saved_and_token_is_never_returned(self) -> None:
        url, settings = SETTINGS["jira"]
        with mock.patch.dict(os.environ, {"PRAMAAN_JIRA_TOKEN": TOKEN}):
            st, _ = self.request_json("POST", "/api/connectors/jira/update", {"base_url": url + "/", "settings": settings, "schedule_minutes": 60}, role="admin")
            self.assertEqual(st, 200)
            _, data = self.request_json("GET", "/api/connectors", role="admin")
        jira = next(c for c in data["connectors"] if c["id"] == "jira")
        self.assertEqual((jira["base_url"], jira["status"], jira["has_token"], jira["schedule_minutes"]), (url, "ready", True, 60))
        self.assertNotIn(TOKEN, json.dumps(data))
        dump = "\n".join(self.conn.iterdump())
        self.assertNotIn(TOKEN, dump)
        self.assertIn("CONNECTOR_UPDATED", dump)

    def test_bad_settings_are_refused(self) -> None:
        for connector_id, body in (
            ("jira", {"base_url": "http://acme.atlassian.net"}),
            ("jira", {"base_url": "https://attacker.example"}),
            ("jira", {"base_url": "https://attacker.example/#.atlassian.net"}),
            ("databricks", {"base_url": "https://attacker.example?.azuredatabricks.net"}),
            ("github", {"base_url": "https://user:pw@github.acme.com/api/v3"}),
            ("github", {"settings": {"repositories": "../../user"}}),
            ("confluence", {"settings": {"spaces": 'GRC") or type=page'}}),
            ("sharepoint", {"base_url": "https://attacker.example/sites/GRC"}),
            ("sharepoint", {"base_url": "https://acme.sharepoint.com/sites/GRC/../../x"}),
            ("sharepoint", {"settings": {"tenant_id": "../evil"}}),
            ("sharepoint", {"settings": {"client_id": "not-an-id"}}),
            ("jira", {"settings": {"email": "a:b@acme.com"}}),
            ("jira", {"settings": {"unknown": "x"}}),
            ("jira", {"settings": {"jql": 5}}),
            ("jira", {"schedule_minutes": 7}),
            ("jira", {"control_id": "CTL-NONE"}),
        ):
            self.assertEqual(self.request_json("POST", f"/api/connectors/{connector_id}/update", body, role="admin")[0], 400, body)
        self.assertEqual(self.request_json("POST", "/api/connectors/sap/update", {}, role="admin")[0], 404)

    def test_unconfigured_connector_reports_what_is_missing(self) -> None:
        st, data = self.request_json("POST", "/api/connectors/databricks/test", {}, role="admin")
        self.assertEqual((st, data["run"]["status"]), (200, "failed"))
        self.assertIn("Address", data["run"]["message"])


class _FakeSystem(BaseHTTPRequestHandler):
    seen: list[str] = []

    def do_POST(self) -> None:
        self.path += " " + self.rfile.read(int(self.headers["Content-Length"])).decode()
        self.do_GET()

    def do_GET(self) -> None:
        self.seen.append(self.path)
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/stolen")
        elif self.path == "/busy" and self.seen.count("/busy") == 1:
            self.send_response(429)
            self.send_header("Retry-After", "0")
        elif self.path == "/denied":
            self.send_response(401)
        else:
            self.send_response(200)
        body = b"<html>" if self.path == "/page" else b'{"ok": true}'
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args: Any) -> None:
        pass


class HttpClientTests(TestCase):
    def setUp(self) -> None:
        _FakeSystem.seen = []
        self.server = HTTPServer(("127.0.0.1", 0), _FakeSystem)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path: str) -> Any:
        return http.get_json(self.url + path, {"Authorization": f"Bearer {TOKEN}"})

    def test_redirects_are_refused(self) -> None:
        with self.assertRaisesRegex(ConnectorError, "redirected"):
            self.get("/redirect")
        self.assertNotIn("/stolen", _FakeSystem.seen)

    def test_rate_limit_is_retried(self) -> None:
        self.assertEqual(self.get("/busy"), {"ok": True})

    def test_form_is_posted(self) -> None:
        self.assertEqual(http.post_form(self.url + "/token", {"client_secret": "a&b"}), {"ok": True})
        self.assertEqual(_FakeSystem.seen, ["/token client_secret=a%26b"])

    def test_errors_are_plain_and_hide_the_token(self) -> None:
        for path, expected in (("/denied", "token was rejected"), ("/page", "did not return JSON")):
            with self.assertRaisesRegex(ConnectorError, expected) as caught:
                self.get(path)
            self.assertNotIn(TOKEN, str(caught.exception))
        with mock.patch.object(http, "MAX_RESPONSE_BYTES", 4), self.assertRaisesRegex(ConnectorError, "too large"):
            self.get("/big")
