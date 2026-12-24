"""Audits: stages, findings, management actions, heatmap, reports and upgrading older findings."""

from __future__ import annotations

from typing import Any

from app.core.crypto import utc_offset_date
from app.db.audit_log import verify_audit_chain
from app.db.schema import init_db
from tests.base import HttpApiTestCase

AUDIT, PLANNED = "AUD-001", "AUD-002"  # The sample audits: one agreeing actions, one still planned.
PLAN = {"title": "Vendor audit", "scope": "Supplier feeds", "lead_auditor": "Sarah Al-Mansoor", "starts_on": "2026-01-05", "ends_on": "2026-02-05"}
ACTION = {"action_plan": "Refresh the check every month", "owner": "Priya Nair", "due_date": utc_offset_date(20)}
FINDING = {"title": "Late access review", "control_id": "CTL-A01-02", "rating": "unsatisfactory", "finding_detail": "Two reviews were missed."}


class AuditTests(HttpApiTestCase):
    def post(self, path: str, body: dict[str, Any] | None = None, role: str = "auditor") -> tuple[int, dict[str, Any]]:
        return self.request_json("POST", path, body or {}, role=role)

    def audit(self, audit_id: str = AUDIT) -> dict[str, Any]:
        return next(e for e in self.request_json("GET", "/api/audit")[1]["engagements"] if e["id"] == audit_id)

    def finding(self, finding_id: str) -> dict[str, Any]:
        return next(f for f in self.request_json("GET", "/api/audit")[1]["findings"] if f["id"] == finding_id)

    def act(self, finding_id: str, action: str, body: dict[str, Any], role: str) -> int:
        return self.post(f"/api/assurance/findings/{finding_id}/{action}", body, role)[0]

    def finish(self, finding_id: str) -> None:
        self.assertEqual(self.act(finding_id, "complete", {"note": "Done"}, "owner"), 200)
        self.assertEqual(self.act(finding_id, "check", {"outcome": "close", "note": "Tested again"}, "auditor"), 200)

    def advance(self, audit_id: str = AUDIT) -> int:
        return self.post(f"/api/audit/engagements/{audit_id}/advance")[0]

    def issue(self, kind: str, **changes: Any) -> tuple[int, dict[str, Any]]:
        return self.post(f"/api/audit/reports/{kind}", {"engagement_id": AUDIT, "opinion": "needs_improvement", "summary": "Two gaps.", **changes})

    def test_an_audit_only_moves_on_when_its_conditions_are_met(self) -> None:
        self.assertEqual([self.finding(f"AUD-F-00{n}")["status"] for n in (1, 2, 3)], ["in_progress", "no_action", "awaiting_response"])
        self.assertIn("AUD-F-003", self.audit()["missing"][0])
        self.assertEqual(self.advance(), 409)
        self.assertEqual(self.issue("executive")[0], 409)  # Not at the Report stage yet.
        self.assertEqual(self.act("AUD-F-003", "respond", ACTION, "owner"), 200)
        self.assertEqual(self.advance(), 200)

        self.assertEqual(self.advance(), 409)
        self.assertEqual(self.issue("executive")[0], 201)
        self.assertEqual(self.audit()["missing"], ["Issue the technology report."])
        self.assertEqual(self.issue("technology")[0], 201)
        self.assertEqual(self.advance(), 200)

        self.assertEqual(self.advance(), 409)
        self.finish("AUD-F-001")
        self.finish("AUD-F-003")
        self.assertEqual(self.audit()["missing"], [])
        self.assertEqual(self.advance(), 200)
        self.assertEqual((self.audit()["stage"], self.audit()["open_findings"]), ("closed", 0))
        self.assertEqual(self.advance(), 409)
        self.assertEqual(self.issue("executive")[0], 409)
        self.assertEqual(self.post("/api/assurance/findings", {**FINDING, "engagement": self.audit()["title"]})[0], 400)
        self.assertEqual(self.post(f"/api/audit/engagements/{AUDIT}/update", PLAN)[0], 409)
        self.assertTrue(verify_audit_chain(self.conn)["verified"])

    def test_a_finding_added_after_the_reports_needs_new_reports(self) -> None:
        self.act("AUD-F-003", "respond", ACTION, "owner")
        self.advance()
        self.issue("executive")
        self.issue("technology")
        self.conn.execute("UPDATE audit_reports SET issued_at = '2026-01-01T00:00:00Z'")
        self.conn.commit()
        missing = self.audit()["missing"]
        self.assertEqual(len(missing), 2)
        self.assertIn("again", missing[0])

    def test_planning_an_audit(self) -> None:
        st, res = self.post("/api/audit/engagements", PLAN)
        self.assertEqual(st, 201, res)
        self.assertEqual(self.post("/api/audit/engagements", PLAN)[0], 409)  # Same name.
        for changes in ({"title": " "}, {"scope": ""}, {"ends_on": ""}, {"ends_on": "2026-01-01"}, {"starts_on": "soon"}):
            self.assertEqual(self.post("/api/audit/engagements", {**PLAN, "title": "Other", **changes})[0], 400, changes)
        audit = self.audit(res["id"])
        self.assertEqual((audit["stage"], audit["missing"]), ("planning", []))
        self.assertEqual(self.post("/api/assurance/findings", {**FINDING, "engagement": PLAN["title"]})[0], 400)  # Not started.
        self.assertEqual(self.advance(res["id"]), 200)
        self.assertEqual(self.advance(res["id"]), 409)  # No findings yet.
        self.assertEqual(self.post("/api/assurance/findings", {**FINDING, "engagement": PLAN["title"]})[0], 201)
        self.assertEqual(self.post("/api/assurance/findings", FINDING)[0], 400)  # Two audits are open, so one must be named.
        self.assertEqual(self.post(f"/api/audit/engagements/{res['id']}/update", {**PLAN, "scope": "All feeds"})[0], 200)
        self.assertEqual(self.audit(res["id"])["scope"], "All feeds")
        self.assertEqual(self.advance("AUD-NONE"), 404)

    def test_findings_need_every_detail_and_a_real_control(self) -> None:
        self.assertEqual(self.post("/api/assurance/findings", FINDING)[0], 201)  # Only one audit is open.
        for changes in ({"title": ""}, {"finding_detail": " "}, {"control_id": ""}, {"control_id": "CTL-NONE"}, {"rating": ""}, {"rating": "fine"}, {"engagement": "Unknown"}):
            self.assertEqual(self.post("/api/assurance/findings", {**FINDING, **changes})[0], 400, changes)

    def test_audit_and_management_keep_to_their_own_side(self) -> None:
        self.assertEqual(self.post("/api/audit/engagements", PLAN, "admin")[0], 403)
        self.assertEqual(self.post(f"/api/audit/engagements/{AUDIT}/advance", role="executive")[0], 403)
        self.assertEqual(self.post("/api/audit/reports/executive", {"engagement_id": AUDIT}, "compliance")[0], 403)
        self.assertEqual(self.act("AUD-F-003", "respond", ACTION, "auditor"), 403)
        self.assertEqual(self.act("AUD-F-001", "complete", {"note": "x"}, "auditor"), 403)
        self.assertEqual(self.act("AUD-F-001", "check", {"outcome": "close", "note": "x"}, "owner"), 403)

    def test_agreeing_finishing_and_returning_an_action(self) -> None:
        self.assertEqual(self.act("AUD-F-002", "respond", ACTION, "owner"), 409)  # Satisfactory, so nothing to do.
        self.assertEqual(self.act("AUD-F-003", "complete", {"note": "x"}, "owner"), 409)
        for changes in ({"owner": ""}, {"action_plan": ""}, {"due_date": ""}, {"due_date": "2020-01-01"}):
            self.assertEqual(self.act("AUD-F-003", "respond", {**ACTION, **changes}, "owner"), 400, changes)
        self.assertEqual(self.act("AUD-F-003", "respond", ACTION, "owner"), 200)
        self.assertEqual(self.act("AUD-F-003", "check", {"outcome": "close", "note": "x"}, "auditor"), 409)
        self.assertEqual(self.act("AUD-F-003", "complete", {"note": "Refreshed"}, "owner"), 200)
        self.assertEqual(self.act("AUD-F-003", "respond", ACTION, "owner"), 409)  # Internal Audit is checking it.
        self.assertEqual(self.act("AUD-F-003", "check", {"outcome": "maybe", "note": "x"}, "auditor"), 400)
        self.assertEqual(self.act("AUD-F-003", "check", {"outcome": "return", "note": "One product line is missing"}, "auditor"), 200)
        f = self.finding("AUD-F-003")
        self.assertEqual((f["status"], f["check_note"], f["completed_at"]), ("in_progress", "One product line is missing", None))
        self.finish("AUD-F-003")
        self.assertEqual(self.finding("AUD-F-003")["status"], "closed")

    def test_nobody_checks_their_own_action(self) -> None:
        self.act("AUD-F-003", "respond", {**ACTION, "owner": "Sarah Al-Mansoor"}, "owner")
        self.act("AUD-F-003", "complete", {"note": "Done"}, "owner")
        self.assertEqual(self.act("AUD-F-003", "check", {"outcome": "close", "note": "x"}, "auditor"), 403)

    def test_heatmap_takes_the_worst_colour(self) -> None:
        def tone(area: str, column: str) -> str:
            areas = self.request_json("GET", "/api/audit/heatmap")[1]["areas"]
            return next(a for a in areas if a["code"] == area)["cells"][column]["tone"]

        self.assertEqual([tone("A07", c) for c in ("controls", "findings", "issues", "evidence", "risks", "measures")],
                         ["red", "amber", "red", "amber", "red", "red"])
        self.assertEqual((tone("A02", "controls"), tone("A02", "findings"), tone("A09", "findings")), ("green", "none", "green"))
        self.conn.execute("UPDATE audit_finding_responses SET due_date = '2020-01-01'")
        self.conn.commit()
        self.assertEqual(tone("A07", "findings"), "red")  # Its action is overdue.

    def test_reports_suit_their_readers_and_issued_ones_do_not_change(self) -> None:
        _, executive = self.request_json("GET", f"/api/audit/reports/executive?engagement={AUDIT}", role="executive")
        self.assertEqual(executive["audience"], "Risk Council and Executives")
        self.assertEqual({d["id"] for d in executive["decisions"]}, {"EXC-002", "AUD-F-003"})
        self.assertEqual([r["id"] for r in executive["risks"]], ["RSK-001", "RSK-009", "RSK-002", "RSK-006"])
        self.assertTrue(executive["sample_data"])
        _, technology = self.request_json("GET", f"/api/audit/reports/technology?engagement={AUDIT}", role="owner")
        self.assertEqual(technology["audience"], "CTO, CIO, TPM, TDM and Technology Leads")
        self.assertEqual(technology["issues"][0]["severity"], "critical")
        self.assertNotIn("effective", {c["effectiveness"] for c in technology["controls"]})
        self.assertEqual(sum(g["stopped"] for g in technology["gates"]), 5)
        self.assertNotIn("decisions", technology)
        for path in ("reports/board?engagement=AUD-001", "reports/executive?engagement=AUD-NONE", "issued/RPT-NONE"):
            self.assertEqual(self.request_json("GET", f"/api/audit/{path}")[0], 404, path)

        self.act("AUD-F-003", "respond", ACTION, "owner")
        self.advance()
        for changes in ({"opinion": ""}, {"opinion": "great"}, {"summary": " "}):
            self.assertEqual(self.issue("executive", **changes)[0], 400, changes)
        report_id = self.issue("executive")[1]["id"]
        self.finish("AUD-F-003")
        _, issued = self.request_json("GET", f"/api/audit/issued/{report_id}", role="executive")
        self.assertTrue(issued["unchanged"])
        self.assertEqual((issued["summary"], issued["counts"]["open_findings"]), ("Two gaps.", 2))
        self.conn.execute("UPDATE audit_reports SET content_json = replace(content_json, 'Two gaps', 'No gaps')")
        self.conn.commit()
        self.assertFalse(self.request_json("GET", f"/api/audit/issued/{report_id}")[1]["unchanged"])

    def test_older_findings_are_kept_and_given_an_audit(self) -> None:
        self.conn.executescript(
            """PRAGMA foreign_keys = OFF;
            DROP TABLE audit_reports; DROP TABLE audit_finding_responses; DROP TABLE audit_engagements;
            ALTER TABLE auditor_findings DROP COLUMN recommendation; ALTER TABLE auditor_findings DROP COLUMN check_note;
            ALTER TABLE auditor_findings DROP COLUMN checked_by; ALTER TABLE auditor_findings DROP COLUMN closed_at;"""
        )
        init_db(self.db_file)
        init_db(self.db_file)
        data = self.request_json("GET", "/api/audit")[1]
        self.assertEqual([(e["stage"], e["findings"], e["ends_on"]) for e in data["engagements"]], [("fieldwork", 3, None)])
        self.assertEqual(self.finding("AUD-F-001")["status"], "awaiting_response")
        self.assertEqual(self.advance(data["engagements"][0]["id"]), 200)
