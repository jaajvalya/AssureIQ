"""Three Lines RBAC, Segregation of Duties (SoD) & Delegated Authority Matrix Tests."""

from __future__ import annotations

from app.core.errors import AuthorityMatrixError, ThreeLinesReadOnlyError
from app.core.rbac import PERSONAS, require_auditor_role, require_management_write
from tests.base import HttpApiTestCase


class TestRbacAndSod(HttpApiTestCase):
    def test_three_lines_helpers(self) -> None:
        require_management_write(PERSONAS["compliance"], self.conn, "TEST_WRITE", "CTL-A01-01")
        require_auditor_role(PERSONAS["auditor"])
        with self.assertRaises(ThreeLinesReadOnlyError):
            require_management_write(PERSONAS["auditor"], self.conn, "TEST_WRITE", "CTL-A01-01")
        with self.assertRaises(AuthorityMatrixError):
            require_auditor_role(PERSONAS["owner"])

    def test_auditor_blocked_from_management_writes_over_http(self) -> None:
        status, body = self.request_json(
            "POST",
            "/api/obligations",
            {"title": "Unauthorized Auditor Write"},
            role="auditor",
        )
        self.assertEqual(status, 403)
        self.assertEqual(body.get("code"), "THREE_LINES_READONLY")

        # Auditor CAN record independent 3rd-line findings in M13
        status_ok, finding = self.request_json(
            "POST",
            "/api/assurance/findings",
            {"title": "Independent Sampling Finding", "control_id": "CTL-A07-01", "rating": "needs_improvement", "finding_detail": "One sample failed"},
            role="auditor",
        )
        self.assertEqual(status_ok, 201)
        self.assertIn("finding", finding)

    def test_exception_sod_and_delegated_authority_matrix(self) -> None:
        # EXC-002 is High residual risk, requested by Priya Nair (owner)
        # 1. Self-approval by requestor blocked (SoD)
        st_sod, err_sod = self.request_json(
            "POST", "/api/exceptions/EXC-002/decision", {"decision": "approved"}, role="owner"
        )
        self.assertEqual(st_sod, 403)
        self.assertEqual(err_sod.get("code"), "SOD_VIOLATION")

        # 2. High residual risk blocked for 2nd-line compliance (requires Executive / CDO)
        st_auth, err_auth = self.request_json(
            "POST", "/api/exceptions/EXC-002/decision", {"decision": "approved"}, role="compliance"
        )
        self.assertEqual(st_auth, 403)
        self.assertEqual(err_auth.get("code"), "AUTHORITY_MATRIX")

        # 3. Executive approves successfully
        st_ok, res_ok = self.request_json(
            "POST", "/api/exceptions/EXC-002/decision", {"decision": "approved"}, role="executive"
        )
        self.assertEqual(st_ok, 200)
        self.assertEqual(res_ok["status"], "approved")

    def test_issue_closure_requires_passed_retest_and_sod(self) -> None:
        # ISS-001 is owned by Priya Nair (owner)
        # 1. Blocked without passed retest & evidence
        st_no_retest, _ = self.request_json(
            "POST", "/api/issues/ISS-001/close", {"retest_passed": False, "retest_evidence_id": ""}, role="compliance"
        )
        self.assertEqual(st_no_retest, 400)

        # 2. Blocked by SoD when owner tries to close own issue
        st_owner, err_owner = self.request_json(
            "POST", "/api/issues/ISS-001/close", {"retest_passed": True, "retest_evidence_id": "EVD-004"}, role="owner"
        )
        self.assertEqual(st_owner, 403)
        self.assertEqual(err_owner.get("code"), "SOD_VIOLATION")

        # 3. Succeeds when 2nd Line verifies passed retest with evidence
        st_ok, closed = self.request_json(
            "POST", "/api/issues/ISS-001/close", {"retest_passed": True, "retest_evidence_id": "EVD-004"}, role="compliance"
        )
        self.assertEqual(st_ok, 200)
        self.assertEqual(closed["status"], "closed")
