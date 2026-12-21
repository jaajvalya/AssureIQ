"""End-to-end automated verification tests for AssureIQ EDP Compliance Platform.

Verifies:
- Schema & seed data integrity across all 20 entities, 10 EDP areas & 45 elements
- All 15 UAT scenarios (UAT-01..UAT-15)
- Segregation of Duties (FR-048 / UAT-12)
- Three Lines Independence read-only enforcement for 3rd-Line Auditor (FR-044 / NFR-18 / UAT-11)
- Policy-as-Code evaluation & waiver override (FR-010..016 / UAT-04)
- SHA-256 Evidence integrity & Hash-chained Audit Log verification (FR-027 / NFR-06)
- Audit Pack ZIP generation (FR-043 / RPT-15)
"""

from __future__ import annotations

import io
import json
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import app.db as db_mod
from app.engine import (
    PERSONAS,
    ComplianceError,
    build_audit_pack_zip,
    evaluate_policy,
    recompute_measure,
    require_management_write,
    run_uat_verification_suite,
    traverse_lineage_impact,
    verify_evidence_integrity,
)
from app.seed import seed_database


class TestAssureIQPlatform(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_db_path = db_mod.DB_PATH
        db_mod.DB_PATH = Path(self.tmp.name) / "test_compliance.db"
        seed_database(force=True)
        self.conn = db_mod.get_conn()

    def tearDown(self) -> None:
        self.conn.close()
        db_mod.DB_PATH = self.orig_db_path
        self.tmp.cleanup()

    def test_seed_completeness(self) -> None:
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM edp_area_elements").fetchone()[0], 45)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM maturity_assessments").fetchone()[0], 10)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM integrations").fetchone()[0], 14)
        self.assertGreaterEqual(self.conn.execute("SELECT COUNT(*) FROM obligations").fetchone()[0], 16)
        self.assertGreaterEqual(self.conn.execute("SELECT COUNT(*) FROM controls").fetchone()[0], 17)
        self.assertGreaterEqual(self.conn.execute("SELECT COUNT(*) FROM measures").fetchone()[0], 10)

    def test_all_15_uat_scenarios_pass(self) -> None:
        results = run_uat_verification_suite(self.conn)
        self.assertEqual(len(results), 15)
        failed = [r for r in results if not r["passed"]]
        self.assertEqual(failed, [], f"Failed UAT scenarios: {failed}")

    def test_hash_chain_and_evidence_integrity(self) -> None:
        chain = db_mod.verify_audit_chain(self.conn)
        self.assertTrue(chain["verified"])
        self.assertGreaterEqual(chain["total_entries"], 7)

        ev = verify_evidence_integrity(self.conn, PERSONAS["auditor"], "EVD-001")
        self.assertTrue(ev["intact"])
        self.assertEqual(ev["stored_hash"], ev["computed_hash"])

    def test_three_lines_auditor_readonly(self) -> None:
        with self.assertRaises(ComplianceError) as ctx:
            require_management_write(PERSONAS["auditor"], self.conn, "MODIFY_CONTROL", "CTL-A01-01")
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.code, "THREE_LINES_READONLY")

    def test_policy_waiver_honour_and_block(self) -> None:
        blocked = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-002",
            {"asset": "customer_profiles_curated", "requested_purpose": "unauthorized_resale", "dry_run": False},
        )
        self.assertEqual(blocked["outcome"], "BLOCK")
        self.assertIsNotNone(blocked["evidence_id"])

        waived = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-002",
            {"asset": "customer_profiles_curated", "requested_purpose": "churn_pilot_q4", "dry_run": False},
        )
        self.assertEqual(waived["outcome"], "ALLOW_WITH_WAIVER")
        self.assertEqual(waived["waiver_ref"], "EXC-001")

    def test_deterministic_measure_recomputation(self) -> None:
        res = recompute_measure(self.conn, PERSONAS["compliance"], "MSR-001")
        self.assertTrue(res["reproducible_identical"])
        self.assertEqual(res["previous_value"], res["recomputed_value"])

    def test_lineage_blast_radius(self) -> None:
        imp = traverse_lineage_impact(self.conn, "AST-002")
        self.assertEqual(imp["breaking_change_risk"], "HIGH")
        self.assertGreaterEqual(imp["downstream_count"], 4)

    def test_audit_pack_zip_export(self) -> None:
        raw = build_audit_pack_zip(self.conn, "ALL", "2026-Q4")
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            names = set(zf.namelist())
            self.assertIn("manifest.json", names)
            self.assertIn("controls.json", names)
            self.assertIn("evidence.json", names)
            self.assertIn("auditor_findings.json", names)
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertTrue(manifest["audit_chain_verification"]["verified"])


if __name__ == "__main__":
    unittest.main()
