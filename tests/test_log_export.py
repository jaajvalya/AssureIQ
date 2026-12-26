"""Copying data and logs to MongoDB: content, changes, resuming after failures, and sign-in tracking."""

from __future__ import annotations

import os
import unittest
import uuid
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest import mock

from app.config import SETTINGS
from app.core.logs import start_logging
from app.seed import seed_database
from app.services import data_mirror, log_export
from app.services.data_mirror import copy_data, mirrored_tables, pending_changes, stop_tracking
from app.services.log_export import LogExporter, copy_new_entries
from tests.base import TEST_PASSWORD, ComplianceTestCase, HttpApiTestCase


class _BulkWriteError(Exception):
    def __init__(self, *codes: int) -> None:
        super().__init__("bulk write")
        self.details = {"writeErrors": [{"code": c} for c in codes]}


class _Collection:
    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}
        self.fail: Exception | None = None

    def insert_many(self, docs: list[dict[str, Any]], ordered: bool) -> None:
        if self.fail:
            raise self.fail
        repeats = [d for d in docs if d["_id"] in self.docs]
        for d in docs:
            self.docs.setdefault(d["_id"], d)
        if repeats:
            raise _BulkWriteError(*[11000] * len(repeats))


class _Database(dict):
    def __missing__(self, name: str) -> _Collection:
        self[name] = _Collection()
        return self[name]

    def docs(self, name: str) -> list[dict[str, Any]]:
        return list(self[name].docs.values())


class CopyTests(ComplianceTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.db = _Database()

    def log(self, message: str, username: str | None = None, category: str = "server") -> None:
        self.conn.execute(
            "INSERT INTO app_logs (created_at, level, category, message, username) VALUES ('2026-12-24T01:00:00Z', 'INFO', ?, ?, ?)",
            (category, message, username),
        )
        self.conn.commit()

    def test_every_log_is_copied_once(self) -> None:
        self.log("Server started")
        self.log("GET /api/risks -> 200", "pnair", "view")
        self.log("Sign-in failed for an unknown username", None, "auth")
        copy_new_entries(self.conn, self.db)
        count = lambda table: self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        self.assertEqual(len(self.db.docs("audit_log")), count("audit_log"))
        self.assertEqual(len(self.db.docs("gate_decisions")), count("gate_decisions"))
        self.assertEqual([d["message"] for d in self.db.docs("app_log")], ["Server started"])
        self.assertEqual([d.get("username") for d in self.db.docs("user_log")], ["pnair", None])
        self.assertEqual([d["message"] for d in self.db.docs("api_log")], ["GET /api/risks -> 200"])
        self.assertEqual(self.db.docs("app_log")[0]["time"], datetime(2026, 12, 24, 1, tzinfo=timezone.utc))
        audit = next(d for d in self.db.docs("audit_log") if d["action"] == "EXCEPTION_APPROVED")
        self.assertEqual(audit["after"]["status"], "approved")
        self.assertTrue(audit["entry_hash"])

        self.assertEqual(copy_new_entries(self.conn, self.db), 0)
        self.conn.execute("DELETE FROM log_export_positions")  # As if interrupted before the position was saved.
        self.conn.commit()
        self.assertGreater(copy_new_entries(self.conn, self.db), 0)
        self.assertEqual(len(self.db.docs("audit_log")), count("audit_log"))

    def test_failures_keep_entries_for_later(self) -> None:
        self.log("Server started")
        for failure in (ConnectionError("down"), _BulkWriteError(11000, 121)):
            self.db["app_log"].fail = failure
            with self.assertRaises(type(failure)):
                copy_new_entries(self.conn, self.db)
            self.assertEqual(log_export.last_copied_log_id(self.conn), 0)
        self.db["app_log"].fail = None
        copy_new_entries(self.conn, self.db)
        self.assertEqual(len(self.db.docs("app_log")), 1)

    def test_more_than_one_batch(self) -> None:
        for i in range(7):
            self.log(f"entry {i}")
        with mock.patch.object(log_export, "BATCH_SIZE", 3):
            copy_new_entries(self.conn, self.db)
        docs = self.db.docs("app_log")
        self.assertEqual([d["message"] for d in docs], [f"entry {i}" for i in range(7)])
        self.assertEqual([d["entry"] for d in docs], sorted(d["entry"] for d in docs))

    def test_connector_runs_are_copied_when_finished(self) -> None:
        self.conn.executemany(
            """INSERT INTO connector_runs (id, connector_id, run_type, trigger_type, triggered_by, started_at, finished_at, status)
               VALUES (?, 'jira', 'sync', 'manual', 'x', '2026-12-24T01:00:00Z', ?, ?)""",
            [("R1", "2026-12-24T01:01:00Z", "success"), ("R2", None, "running"), ("R3", "2026-12-24T01:02:00Z", "failed")],
        )
        self.conn.commit()
        copy_new_entries(self.conn, self.db)
        self.assertEqual([d["run_id"] for d in self.db.docs("connector_runs")], ["R1"])
        self.conn.execute("UPDATE connector_runs SET status = 'failed', finished_at = '2026-12-24T01:03:00Z' WHERE id = 'R2'")
        self.conn.commit()
        copy_new_entries(self.conn, self.db)
        self.assertEqual([d["run_id"] for d in self.db.docs("connector_runs")], ["R1", "R2", "R3"])

    def test_reset_demo_data_is_copied_again(self) -> None:
        copy_new_entries(self.conn, self.db)
        audits = len(self.db.docs("audit_log"))
        seed_database(force=True)
        copy_new_entries(self.conn, self.db)
        self.assertGreater(len(self.db.docs("audit_log")), audits)
        self.assertEqual(log_export._position(self.conn, "gate_decisions"),
                         self.conn.execute("SELECT MAX(rowid) FROM gate_decisions").fetchone()[0])

    def test_problems_are_explained_without_the_address(self) -> None:
        class ServerSelectionTimeoutError(Exception):
            pass

        refused = Exception("auth failed for mongodb://user:hunter2@host")
        refused.code = 18  # type: ignore[attr-defined]
        for err, expected in (
            (ServerSelectionTimeoutError("host:27017"), "cannot be reached"), (refused, "refused the username or password"),
            (ModuleNotFoundError("pymongo"), "make setup"), (RuntimeError("mongodb://user:hunter2@host"), "RuntimeError"),
        ):
            message = log_export._explain(err)
            self.assertIn(expected, message)
            self.assertNotIn("hunter2", message)
        self.assertNotIn("hunter2", repr(replace(SETTINGS, mongodb_uri="mongodb://user:hunter2@host")))

    def test_nothing_starts_without_an_address(self) -> None:
        exporter = LogExporter()
        exporter.start("", "pramaan")()
        self.assertEqual(exporter.status(self.conn)["state"], "off")

    @unittest.skipUnless(os.environ.get("PRAMAAN_TEST_MONGODB_URI"), "needs a real MongoDB")
    def test_against_a_real_mongodb(self) -> None:
        client = log_export._connect(os.environ["PRAMAAN_TEST_MONGODB_URI"])
        name = f"pramaan_test_{uuid.uuid4().hex[:8]}"
        try:
            self.log("Server started")
            copy_new_entries(self.conn, client[name])
            self.conn.execute("DELETE FROM log_export_positions")
            self.conn.commit()
            copy_new_entries(self.conn, client[name])
            copy_data(self.conn, client[name], "test")
            self.conn.execute("UPDATE risks_kris SET title = 'Changed' WHERE id = 'RSK-001'")
            self.conn.execute("DELETE FROM lineage_edges")
            self.conn.commit()
            copy_data(self.conn, client[name], "test")
            self.assertEqual(client[name]["risks_kris"].find_one({"id": "RSK-001"})["title"], "Changed")
            self.assertEqual(client[name]["lineage_edges"].count_documents({}), 0)
            self.assertEqual(client[name]["app_log"].count_documents({}), 1)
            self.assertEqual(client[name]["audit_log"].count_documents({}),
                             self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0])
        finally:
            client.drop_database(name)
            client.close()


class MirrorTests(ComplianceTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.db: dict[str, dict[str, dict[str, Any]]] = {}
        self.enterContext(mock.patch.object(data_mirror, "_write", self.write))
        self.enterContext(mock.patch.object(data_mirror, "_stored_ids", lambda name, inst: {i for i, d in self.db.get(name, {}).items() if d["installation"] == inst}))

    def write(self, name: str, upserts: list[dict[str, Any]], deletes: list[str]) -> None:
        self.db.setdefault(name, {}).update({d["_id"]: d for d in upserts})
        for i in deletes:
            self.db[name].pop(i, None)

    def copy(self, installation: str = "A") -> int:
        class Names(dict):
            def __missing__(self, name: str) -> str:
                return name

        return copy_data(self.conn, Names(), installation)

    def assert_same(self) -> None:
        for table, key in mirrored_tables(self.conn).items():
            rows = [dict(r) for r in self.conn.execute(f"SELECT * FROM {table}")]
            stored = [{k: v for k, v in d.items() if k not in ("_id", "installation")} for d in self.db.get(table, {}).values() if d["installation"] == "A"]
            order = lambda r: [str(r[c]) for c in key]
            self.assertEqual(sorted(stored, key=order), sorted(rows, key=order), table)

    def test_changes_and_deletions_follow(self) -> None:
        self.copy()
        self.assert_same()
        self.assertEqual(self.copy(), 0)
        self.conn.execute("UPDATE risks_kris SET owner = 'New owner' WHERE id = 'RSK-001'")
        self.conn.execute("DELETE FROM lineage_edges")
        self.conn.execute("UPDATE platform_settings SET key = 'renamed' WHERE key = 'workspace_name'")
        self.conn.execute(
            """INSERT INTO connector_records (connector_id, record_type, external_id, title, status, owner, url,
               source_updated_at, payload_json, first_seen_at, last_seen_at)
               VALUES ('jira', 'issue', 'A:1', 't', 's', 'o', 'u', 'now', '{}', 'now', 'now')"""
        )
        self.conn.execute("INSERT INTO uploaded_files (id, filename, purpose, size_bytes, sha256, content, result, uploaded_by, uploaded_at) "
                          "VALUES ('F1', 'a.pdf', 'document', 3, 'x', ?, 'ok', 'x', 'now')", (b"abc",))
        self.conn.commit()
        self.assertGreater(pending_changes(self.conn), 0)
        self.copy()
        self.assertEqual(pending_changes(self.conn), 0)
        self.assert_same()
        seed_database(force=True)
        self.copy()
        self.assert_same()

    def test_passwords_and_sessions_are_never_copied(self) -> None:
        self.conn.execute("INSERT INTO auth_credentials (user_id, password_hash, must_change_password, password_changed_at) VALUES ('USR-001', 'the-hash', 0, 'now')")
        self.conn.commit()
        self.copy()
        self.assertFalse([name for name in self.db if name.startswith("auth_")])
        self.assertNotIn("the-hash", str(self.db))

    def test_a_failed_copy_is_repeated_and_others_are_left_alone(self) -> None:
        self.db["assets"] = {"B:1": {"_id": "B:1", "installation": "B"}, "A:gone": {"_id": "A:gone", "installation": "A"}}
        with mock.patch.object(data_mirror, "_write", side_effect=ConnectionError), self.assertRaises(ConnectionError):
            self.copy()
        self.copy()
        self.assert_same()
        self.assertIn("B:1", self.db["assets"])  # Another Attestra's record.

    def test_turning_it_off_and_on_copies_everything_again(self) -> None:
        self.copy()
        stop_tracking(self.conn)
        self.conn.execute("UPDATE assets SET owner = 'Changed while off'")
        self.conn.execute("DELETE FROM risk_history")
        self.conn.commit()
        self.assertEqual(pending_changes(self.conn), 0)
        self.copy()
        self.assert_same()

    def test_a_new_address_starts_from_the_beginning(self) -> None:
        self.conn.execute("INSERT INTO log_export_positions VALUES ('audit_log', 5)")
        log_export._check_target(self.conn, "mongodb://u:one@first", "pramaan")
        self.assertEqual(log_export._position(self.conn, "audit_log"), 0)
        self.conn.execute("INSERT INTO log_export_positions VALUES ('audit_log', 5)")
        log_export._check_target(self.conn, "mongodb://u:changed-password@first", "pramaan")
        self.assertEqual(log_export._position(self.conn, "audit_log"), 5)
        log_export._check_target(self.conn, "mongodb://u:one@second", "pramaan")
        self.assertEqual(log_export._position(self.conn, "audit_log"), 0)


class SignInLogTests(HttpApiTestCase):
    def test_sign_ins_are_tied_to_the_user(self) -> None:
        stop = start_logging(Path(self._tmp.name) / "logs")
        try:
            for password in ("wrong-password-1", TEST_PASSWORD):
                self.request_json("POST", "/api/auth/login", {"username": "pnair", "password": password}, role=None)
            self.request_json("POST", "/api/auth/logout", {}, role="owner")
        finally:
            stop()
        rows = self.conn.execute("SELECT message, username, ip_address FROM app_logs WHERE category = 'auth' ORDER BY id").fetchall()
        self.assertEqual([tuple(r) for r in rows], [
            ("Sign-in failed: wrong password", "pnair", "127.0.0.1"),
            ("Signed in", "pnair", "127.0.0.1"),
            ("Signed out", "pnair", "127.0.0.1"),
        ])
        text = (Path(self._tmp.name) / "logs" / "pramaan.log").read_text(encoding="utf-8")
        self.assertNotIn("wrong-password-1", text)
        self.assertNotIn(TEST_PASSWORD, text)
