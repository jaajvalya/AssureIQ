"""Database Schema, Enterprise Seed Completeness, Audit Hash-Chain & WORM Evidence Tests."""

from __future__ import annotations

from app.core.rbac import PERSONAS
from app.db.audit_log import append_audit_log, verify_audit_chain
from app.services.evidence_service import (
    create_evidence_record,
    verify_all_evidence,
    verify_evidence_integrity,
)
from tests.base import ComplianceTestCase


class TestDatabaseAndCrypto(ComplianceTestCase):
    def test_seed_populates_all_enterprise_entities(self) -> None:
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM obligations").fetchone()[0], 16)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM controls").fetchone()[0], 25)
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM controls WHERE control_category = 'governance'").fetchone()[0],
            8,
        )
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM edp_governance_councils").fetchone()[0], 4)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM edp_governance_domains").fetchone()[0], 6)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM edp_governance_decisions").fetchone()[0], 5)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM policies").fetchone()[0], 7)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM edp_area_elements").fetchone()[0], 45)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM maturity_assessments").fetchone()[0], 10)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM integrations").fetchone()[0], 14)

    def test_audit_hash_chain_valid_and_detects_tampering(self) -> None:
        append_audit_log(
            self.conn, "Marcus Chen", "compliance", "TEST_EVENT", "control", "CTL-A01-01",
            {"status": "old"}, {"status": "new"},
        )
        self.conn.commit()
        check = verify_audit_chain(self.conn)
        self.assertTrue(check["verified"])
        self.assertGreaterEqual(check["total_entries"], 8)

        # Tamper directly in SQLite and verify hash-chain catches it
        self.conn.execute("UPDATE audit_log SET action = 'FORGED_ACTION' WHERE seq = 2")
        tampered = verify_audit_chain(self.conn)
        self.assertFalse(tampered["verified"])
        self.assertIn(2, tampered["broken_sequences"])

    def test_worm_evidence_sha256_integrity_and_tamper_detection(self) -> None:
        ev_id, digest = create_evidence_record(
            self.conn,
            title="Integrity Verification Test Artifact",
            control_id="CTL-A01-02",
            obligation_ids="OBL-002",
            period="2026-Q4",
            asset_refs="AST-002",
            evidence_type="Automated Check",
            payload_content='{"abac_verified": true}',
            collector="Unit Test Runner",
        )
        self.conn.commit()
        self.assertEqual(len(digest), 64)
        self.assertTrue(verify_evidence_integrity(self.conn, PERSONAS["compliance"], ev_id)["intact"])
        self.assertTrue(verify_all_evidence(self.conn)["verified"])

        # Alter payload directly and verify SHA-256 mismatch is flagged
        self.conn.execute("UPDATE evidence SET payload_content = '{\"abac_verified\": false}' WHERE id = ?", (ev_id,))
        res = verify_evidence_integrity(self.conn, PERSONAS["compliance"], ev_id)
        self.assertFalse(res["intact"])
        all_check = verify_all_evidence(self.conn)
        self.assertFalse(all_check["verified"])
        self.assertIn(ev_id, all_check["tampered_ids"])
