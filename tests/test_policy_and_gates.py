"""M03/M04 Policy-as-Code Enforcement Gate, Waiver Scoping, Dry-Run & Break-Glass Tests."""

from __future__ import annotations

from app.core.rbac import PERSONAS
from app.services.policy_service import evaluate_policy, invoke_break_glass
from tests.base import ComplianceTestCase


class TestPolicyAndGates(ComplianceTestCase):
    def test_purpose_gate_blocks_mismatch_and_honors_exact_waiver_scope(self) -> None:
        blocked = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-002",
            {"asset": "product_registrations_curated", "requested_purpose": "unauthorized_resale", "subject": "marketing_team"},
        )
        self.assertEqual(blocked["outcome"], "BLOCK")
        self.assertIsNotNone(blocked["evidence_id"])

        waived = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-002",
            {"asset": "product_registrations_curated", "requested_purpose": "service_outreach_pilot_q4", "subject": "service_team"},
        )
        self.assertEqual(waived["outcome"], "ALLOW_WITH_WAIVER")
        self.assertEqual(waived["waiver_ref"], "EXC-001")

    def test_dry_run_mode_produces_no_audit_or_decision_side_effects(self) -> None:
        before_decisions = self.conn.execute("SELECT COUNT(*) FROM gate_decisions").fetchone()[0]
        before_audit = self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]

        sim = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-004",
            {"asset": "unapproved_supplier_export_tmp", "dry_run": True},
        )
        self.assertEqual(sim["outcome"], "BLOCK")
        self.assertTrue(sim["dry_run"])
        self.assertIsNone(sim["evidence_id"])

        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gate_decisions").fetchone()[0], before_decisions)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0], before_audit)

    def test_dq_gate_failure_auto_raises_remediation_issue(self) -> None:
        res = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-003",
            {"asset": "doe_efficiency_cert_gold", "dq_score": 94.2, "criticality": "critical"},
        )
        self.assertEqual(res["outcome"], "BLOCK")
        self.assertIsNotNone(res["created_issue_id"])
        iss = self.conn.execute("SELECT * FROM issues WHERE id = ?", (res["created_issue_id"],)).fetchone()
        self.assertEqual(iss["severity"], "critical")

    def test_remaining_gate_outcomes(self) -> None:
        def evaluate(policy_id: str, **context) -> dict:
            return evaluate_policy(self.conn, PERSONAS["compliance"], policy_id, {"dry_run": True, **context})

        masked = evaluate("POL-001", asset="product_registrations_curated", classification="PII", caller_role="analyst")
        self.assertIn("masking", masked["reason"].lower())
        warned = evaluate("POL-003", asset="doe_efficiency_cert_gold", dq_score=93.0, criticality="non_critical")
        self.assertEqual(warned["outcome"], "WARN")
        self.assertEqual(evaluate("POL-004", asset="service_manual_vector_idx")["outcome"], "ALLOW")
        breaking = evaluate("POL-005", asset="product_registrations_curated", breaking_change=True)
        self.assertEqual(breaking["outcome"], "BLOCK")

    def test_genai_dlp_quarantines_unmasked_pii_prompt(self) -> None:
        res = evaluate_policy(
            self.conn,
            PERSONAS["compliance"],
            "POL-007",
            {"asset": "service_assistant_gw", "prompt_text": "Please summarize IBAN DE89370400440532013000"},
        )
        self.assertEqual(res["outcome"], "QUARANTINE")

    def test_break_glass_override_creates_mandatory_post_event_review_issue(self) -> None:
        bg = invoke_break_glass(
            self.conn,
            PERSONAS["executive"],
            {
                "policy_id": "POL-006",
                "asset": "doe_efficiency_cert_gold",
                "approver": "Marcus Chen",
                "justification": "Emergency certification report submission failover",
            },
        )
        self.assertEqual(bg["status"], "BREAK_GLASS_LOGGED")
        self.assertTrue(bg["review_issue_id"].startswith("ISS-BG-"))
