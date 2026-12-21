"""M05 Monitoring, M06 NIST SP 800-55 Measures, A06 Lineage & M13 Audit Pack Tests."""

from __future__ import annotations

import io
import zipfile

from app.core.rbac import PERSONAS
from app.services.assurance_service import (
    build_audit_pack_dict,
    build_audit_pack_zip,
    generate_board_report,
)
from app.services.lineage_service import traverse_lineage_impact
from app.services.monitoring_service import recompute_measure, run_control_test
from tests.base import ComplianceTestCase


class TestMonitoringAndAssurance(ComplianceTestCase):
    def test_deficient_control_test_auto_opens_issue_and_updates_effectiveness(self) -> None:
        res = run_control_test(
            self.conn,
            PERSONAS["compliance"],
            "CTL-A03-03",
            {"test_type": "ongoing", "result": "deficient", "summary": "Synthetic reconciliation variance detected"},
        )
        self.assertIsNotNone(res["created_issue_id"])
        ctl = self.conn.execute("SELECT effectiveness FROM controls WHERE id = 'CTL-A03-03'").fetchone()
        self.assertEqual(ctl["effectiveness"], "deficient")

    def test_measure_deterministic_recomputation(self) -> None:
        res = recompute_measure(self.conn, PERSONAS["compliance"], "MSR-001")
        self.assertTrue(res["reproducible_identical"])
        self.assertEqual(res["measure_id"], "MSR-001")
        self.assertEqual(len(res["snapshot_hash"]), 64)

    def test_lineage_blast_radius_impact_analysis(self) -> None:
        impact = traverse_lineage_impact(self.conn, "AST-002")
        self.assertGreaterEqual(impact["downstream_count"], 4)
        downstream_ids = {n["id"] for n in impact["downstream_assets"]}
        self.assertIn("AST-004", downstream_ids)  # High-Risk AI Model
        self.assertIn("AST-007", downstream_ids)  # GenAI Gateway

    def test_board_report_and_audit_pack_zip(self) -> None:
        report = generate_board_report(self.conn, PERSONAS["executive"])
        self.assertTrue(report["id"].startswith("BRPT-"))
        self.assertGreater(report["posture_score"], 0)

        pack = build_audit_pack_dict(self.conn, period="2026-Q4")
        self.assertTrue(pack["pack_metadata"]["audit_chain_verification"]["verified"])

        raw_zip = build_audit_pack_zip(self.conn, period="2026-Q4")
        with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zf:
            names = set(zf.namelist())
            self.assertIn("manifest.json", names)
            self.assertIn("evidence.json", names)
            self.assertIn("README.txt", names)
