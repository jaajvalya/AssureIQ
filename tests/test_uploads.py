"""File upload: access, file checks, evidence and CSV imports."""

from __future__ import annotations

import json
from typing import Any
from unittest import mock
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.api.http_server import AttestraHandler
from app.seed import empty_workspace
from app.services.evidence_service import verify_all_evidence
from app.services.upload_service import MAX_UPLOAD_BYTES
from tests.base import HttpApiTestCase

PDF = b"%PDF-1.7 recall procedure"


class UploadTests(HttpApiTestCase):
    def upload(
        self, content: bytes, filename: str = "policy.pdf", purpose: str = "document", control_id: str = "",
        role: str | None = "admin", content_type: str = "application/octet-stream",
    ) -> tuple[int, dict[str, Any]]:
        query = urlencode({"filename": filename, "purpose": purpose, "control_id": control_id})
        headers = {**self.auth_headers(role), "Content-Type": content_type}
        try:
            with urlopen(Request(f"{self.base_url}/api/uploads?{query}", data=content, headers=headers, method="POST"), timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except HTTPError as err:
            return err.code, json.loads(err.read())

    def count(self, table: str) -> int:
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_document_becomes_evidence_and_changes_are_detected(self) -> None:
        st, saved = self.upload(PDF, control_id="CTL-A04-01")
        self.assertEqual(st, 201, saved)
        self.assertEqual(self.request_raw(f"/api/uploads/{saved['id']}/file", role="admin"), (200, PDF, "application/octet-stream"))
        evidence = self.conn.execute("SELECT * FROM evidence WHERE id = ?", (saved["evidence_id"],)).fetchone()
        self.assertEqual((evidence["control_id"], evidence["evidence_type"]), ("CTL-A04-01", "Uploaded File"))
        self.assertTrue(verify_all_evidence(self.conn, include_files=True)["verified"])
        self.assertEqual(self.upload(PDF, control_id="CTL-A04-01")[0], 409)

        self.conn.execute("UPDATE uploaded_files SET content = ? WHERE id = ?", (PDF + b"!", saved["id"]))
        self.conn.commit()
        _, check = self.request_json("POST", f"/api/evidence/{saved['evidence_id']}/verify", {})
        self.assertFalse(check["intact"])
        self.assertEqual(verify_all_evidence(self.conn, include_files=True)["tampered_ids"], [saved["evidence_id"]])
        self.assertEqual(self.request_json("GET", f"/api/uploads/{saved['id']}/file", role="admin")[0], 409)

    def test_only_administrators_can_upload_or_download(self) -> None:
        _, saved = self.upload(PDF)
        for role, expected in (("owner", 403), ("auditor", 403), (None, 401)):
            self.assertEqual(self.upload(PDF + b"2", role=role)[0], expected)
            self.assertEqual(self.request_json("GET", f"/api/uploads/{saved['id']}/file", role=role)[0], expected)
        self.assertEqual(self.count("uploaded_files"), 1)

    def test_file_is_not_read_before_the_access_check(self) -> None:
        with mock.patch.object(AttestraHandler, "_read_upload") as read:
            for role, expected in (("owner", 403), (None, 401)):
                self.assertEqual(self.upload(b"%PDF-" + b"x" * 3_000_000, role=role)[0], expected)
        read.assert_not_called()

    def test_unsafe_or_mismatched_files_are_refused(self) -> None:
        for content, options, expected in (
            (b"<script>", {"filename": "page.html"}, 400),
            (b"MZ program", {"filename": "report.pdf"}, 400),
            (b"", {}, 400),
            (PDF, {"filename": ""}, 400),
            (PDF, {"purpose": "other"}, 400),
            (PDF, {"control_id": "CTL-NONE"}, 400),
            (PDF, {"purpose": "assets"}, 400),
            (PDF, {"content_type": "text/plain"}, 415),
        ):
            self.assertEqual(self.upload(content, **options)[0], expected, options)
        self.assertEqual(self.count("uploaded_files"), 0)
        _, saved = self.upload(PDF, filename="C:\\temp\\policy.pdf")
        self.assertEqual(saved["filename"], "policy.pdf")

    def test_size_limit(self) -> None:
        request = Request(f"{self.base_url}/api/uploads", data=b"x", headers={
            **self.auth_headers("admin"), "Content-Type": "application/octet-stream", "Content-Length": str(MAX_UPLOAD_BYTES + 1),
        }, method="POST")
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 413)
        caught.exception.close()

    def test_asset_list_adds_then_updates(self) -> None:
        before = self.count("assets")
        st, saved = self.upload("\ufeffName,Domain,Owner,Retention Days\nWarranty claims,Customer,Priya Nair,365\n,,,\n".encode(), "a.csv", "assets")
        self.assertEqual((st, saved["result"]), (201, "1 added, 0 updated"), saved)
        st, saved = self.upload(b"name;domain;owner\nWarranty claims;Customer;Ananya Rao\n", "a.csv", "assets")
        self.assertEqual(saved["result"], "0 added, 1 updated")
        row = self.conn.execute("SELECT owner, retention_days, dq_score, source FROM assets WHERE name = 'Warranty claims'").fetchone()
        self.assertEqual(tuple(row), ("Ananya Rao", 365, None, "upload"))
        self.assertEqual(self.count("assets"), before + 1)

    def test_issue_list_never_changes_status(self) -> None:
        content = b"title,severity,due_date,control_id\nReplace sensor,High,2027-01-31,ctl-a04-01\n"
        self.assertEqual(self.upload(content, "i.csv", "issues")[0], 201)
        row = self.conn.execute("SELECT * FROM issues WHERE title = 'Replace sensor'").fetchone()
        self.assertEqual((row["severity"], row["control_id"], row["platform_area"], row["status"]), ("high", "CTL-A04-01", "A04", "open"))
        self.conn.execute("UPDATE issues SET status = 'closed' WHERE id = ?", (row["id"],))
        self.conn.commit()
        self.upload(content.replace(b"High", b"low"), "i.csv", "issues")
        after = self.conn.execute("SELECT severity, status FROM issues WHERE id = ?", (row["id"],)).fetchone()
        self.assertEqual(tuple(after), ("low", "closed"))

    def test_one_bad_row_imports_nothing(self) -> None:
        before = self.count("issues")
        for content, expected in (
            (b"title,severity\nGood,low\nBad,urgent\n", "Row 3: severity must be"),
            (b"title,due_date\nGood,31/01/2027\n", "Row 2: due_date must be"),
            (b"title,control_id\nGood,\nBad,CTL-NONE\n", "Row 3: control 'CTL-NONE' does not exist"),
            (b"title,severity\n,low\n", "title is missing"),
            (b"title,status\nGood,closed\n", "Not recognised: status"),
            (b"title\nGood,extra\n", "more values than"),
            (b"title\n", "no rows"),
        ):
            st, body = self.upload(content, "i.csv", "issues")
            self.assertEqual(st, 400, content)
            self.assertIn(expected, body["error"])
        self.assertEqual((self.count("issues"), self.count("uploaded_files")), (before, 0))

    def test_emptying_the_workspace_removes_uploads(self) -> None:
        self.upload(PDF, control_id="CTL-A04-01")
        empty_workspace()
        self.assertEqual(self.count("uploaded_files"), 0)
