"""Application logs, workspace setup and database upgrade tests."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from app.core.logs import prune_logs, start_logging
from app.db.schema import init_db
from app.seed import empty_workspace, seed_database
from tests.base import HttpApiTestCase

PAGE_APIS = (
    "/api/dashboard", "/api/obligations", "/api/controls", "/api/policies", "/api/monitoring", "/api/evidence",
    "/api/exceptions", "/api/issues", "/api/risks", "/api/incidents", "/api/edp-areas", "/api/assurance", "/api/audit", "/api/audit/heatmap", "/api/governance",
    "/api/edp-governance", "/api/compliance-config", "/api/connectors", "/api/logs",
)


class LogTests(HttpApiTestCase):
    def test_requests_are_logged_with_user_and_without_query(self) -> None:
        log_dir = Path(self._tmp.name) / "logs"
        stop = start_logging(log_dir)
        try:
            self.request_json("GET", "/api/issues?private=secret-value", role="owner")
            self.request_json("GET", "/api/issues", role=None)
            self.request_json("POST", "/api/issues", {"title": ""}, role="owner")
            logging.getLogger("pramaan").error("boom %s", "here", extra={"category": "connector"})
        finally:
            stop()
        text = (log_dir / "pramaan.log").read_text(encoding="utf-8")
        self.assertIn('"path": "/api/issues"', text)
        self.assertNotIn("secret-value", text)
        rows = self.conn.execute("SELECT level, category, method, username, ip_address, message FROM app_logs ORDER BY id").fetchall()
        self.assertEqual([(r["level"], r["category"], r["method"]) for r in rows],
                         [("INFO", "view", "GET"), ("WARNING", "request", "POST"), ("ERROR", "connector", None)])
        for row in rows[:2]:
            self.assertEqual((row["username"], row["ip_address"]), ("pnair", "127.0.0.1"))

        _, usual = self.request_json("GET", "/api/logs", role="admin")
        self.assertNotIn("view", [log["category"] for log in usual["logs"]])
        self.assertEqual(usual["mongodb"]["state"], "off")
        _, views = self.request_json("GET", "/api/logs?category=view", role="admin")
        self.assertEqual([log["path"] for log in views["logs"]], ["/api/issues"])

        _, found = self.request_json("GET", "/api/logs?level=error&q=boom", role="admin")
        self.assertEqual([log["message"] for log in found["logs"]], ["boom here"])
        _, none = self.request_json("GET", "/api/logs?q=100%25", role="admin")
        self.assertEqual(none["logs"], [])

    def test_old_entries_are_pruned(self) -> None:
        for created in ("2020-01-01T00:00:00Z", "2099-01-01T00:00:00Z"):
            self.conn.execute("INSERT INTO app_logs (created_at, level, category, message) VALUES (?, 'INFO', 'server', 'x')", (created,))
        self.assertEqual(prune_logs(self.conn, 90, last_copied_id=0), 0)  # Not copied to MongoDB yet.
        self.assertEqual(prune_logs(self.conn, 90), 1)


class WorkspaceTests(HttpApiTestCase):
    def test_emptied_workspace_stays_empty_and_every_page_loads(self) -> None:
        _, me = self.request_json("GET", "/api/auth/me")
        self.assertEqual(me["workspace"], {"name": "Rheem", "sample_data": True})
        self.conn.execute("UPDATE connectors SET base_url = 'https://acme.atlassian.net' WHERE id = 'jira'")
        self.conn.commit()

        empty_workspace()
        seed_database(force=False)  # What happens at every server start.

        count = lambda table: self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("obligations", "controls", "assets", "issues", "edp_governance_councils"):
            self.assertEqual(count(table), 0, table)
        self.assertEqual(count("admin_users"), 9)

        _, dash = self.request_json("GET", "/api/dashboard")
        self.assertEqual(dash["overall_status"]["label"], "Not Set Up")
        self.assertEqual([p["label"] for p in dash["posture_trend"]], ["Live"])  # No invented history.
        _, areas = self.request_json("GET", "/api/edp-areas")
        self.assertEqual(areas["lineage_edges"], [])  # The page shows its empty state from this.
        self.assertEqual(self.conn.execute("SELECT base_url FROM connectors WHERE id = 'jira'").fetchone()[0], "https://acme.atlassian.net")
        for path in PAGE_APIS:
            st, body = self.request_json("GET", path, role="admin")
            self.assertEqual(st, 200, (path, body))
        self.assertFalse(self.request_json("GET", "/api/auth/me")[1]["workspace"]["sample_data"])

    def test_opening_the_audit_page_adds_no_audit_entries(self) -> None:
        count = lambda: self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        before = count()
        self.request_json("GET", "/api/governance")
        self.assertEqual(count(), before)

    def test_older_assets_table_is_upgraded_with_its_data(self) -> None:
        old = Path(self._tmp.name) / "old.db"
        conn = sqlite3.connect(old)
        source = self.conn.execute("SELECT sql FROM sqlite_master WHERE name = 'assets'").fetchone()[0]
        old_sql = source.replace("dq_score REAL,", "dq_score REAL NOT NULL DEFAULT 98.0,").replace(",\n    source TEXT NOT NULL DEFAULT 'manual'", "")
        self.assertNotEqual(source, old_sql)
        conn.execute(old_sql)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(assets)")]
        self.assertNotIn("source", cols)
        rows = self.conn.execute(f"SELECT {', '.join(cols)} FROM assets").fetchall()
        conn.executemany(f"INSERT INTO assets VALUES ({', '.join('?' * len(cols))})", [tuple(r) for r in rows])
        conn.commit()
        conn.close()

        init_db(old)
        init_db(old)
        conn = sqlite3.connect(old)
        self.assertEqual(conn.execute("SELECT COUNT(*), MIN(source) FROM assets").fetchone(), (len(rows), "manual"))
        conn.execute("UPDATE assets SET dq_score = NULL")
        conn.close()

    def test_older_risks_table_is_upgraded_with_its_data(self) -> None:
        old = Path(self._tmp.name) / "old_risks.db"
        init_db(old)
        conn = sqlite3.connect(old)
        cols = ["id", "title", "category", "platform_area", "owner", "inherent_score", "residual_score", "appetite_threshold",
                "linked_controls", "kri_name", "kri_current", "kri_unit", "kri_green_max", "kri_yellow_max", "kri_status",
                "preplanned_action", "updated_at"]
        rows = [tuple(r) for r in self.conn.execute(f"SELECT {', '.join(cols)} FROM risks_kris ORDER BY id")]
        conn.executescript(f"DROP TABLE risk_history; DROP TABLE risks_kris; CREATE TABLE risks_kris ({' NOT NULL, '.join(cols)} NOT NULL);")
        conn.executemany(f"INSERT INTO risks_kris VALUES ({', '.join('?' * len(cols))})", rows)
        conn.commit()
        conn.close()

        init_db(old)
        init_db(old)
        conn = sqlite3.connect(old)
        self.assertEqual(conn.execute(f"SELECT {', '.join(cols)} FROM risks_kris ORDER BY id").fetchall(), rows)
        self.assertEqual(conn.execute("SELECT DISTINCT status, treatment, residual_impact FROM risks_kris").fetchall(), [("open", "mitigate", None)])
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""INSERT INTO risk_history (risk_id, recorded_at, actor, event, residual_score, appetite_threshold)
                        VALUES ('RSK-001', 'now', 'x', 'added', 1, 1)""")
        self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        conn.close()
