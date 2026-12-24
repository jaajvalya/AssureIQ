"""Risk Register: scoring, KRIs, reviews, authority, closing and history."""

from __future__ import annotations

from typing import Any

from app.core.crypto import utc_offset_date
from app.db.audit_log import verify_audit_chain
from app.services.risk_service import kri_status
from tests.base import HttpApiTestCase

NEW_RISK: dict[str, Any] = {
    "title": "Supplier sensor feed stops", "category": "Supply", "owner": "Priya Nair", "preplanned_action": "Switch to the backup feed.",
    "inherent_likelihood": 4, "inherent_impact": 4, "residual_likelihood": 2, "residual_impact": 4,
    "next_review_date": utc_offset_date(90), "control_ids": ["CTL-A04-01"],
}


class RiskRegisterTests(HttpApiTestCase):
    def add(self, role: str = "owner", **changes: Any) -> tuple[int, dict[str, Any]]:
        return self.request_json("POST", "/api/risks", {**NEW_RISK, **changes}, role=role)

    def act(self, risk_id: str, action: str, body: dict[str, Any], role: str = "owner") -> tuple[int, dict[str, Any]]:
        return self.request_json("POST", f"/api/risks/{risk_id}/{action}", body, role=role)

    def risk(self, risk_id: str) -> dict[str, Any]:
        return next(r for r in self.request_json("GET", "/api/risks")[1]["risks"] if r["id"] == risk_id)

    def test_kri_direction_follows_its_limits(self) -> None:
        for current, green, amber, expected in (
            (0.5, 0.5, 1.5, "green"), (1.0, 0.5, 1.5, "yellow"), (2.2, 0.5, 1.5, "red"), (1, 0, 0, "red"),
            (99, 99, 97.5, "green"), (98, 99, 97.5, "yellow"), (96.4, 99, 97.5, "red"),
        ):
            self.assertEqual(kri_status(current, green, amber), expected, (current, green, amber))

    def test_sample_risks_agree_with_the_rules(self) -> None:
        for r in self.request_json("GET", "/api/risks")[1]["risks"]:
            self.assertEqual(r["residual_score"], r["residual_likelihood"] * r["residual_impact"])
            self.assertEqual(r["kri_status"], kri_status(r["kri_current"], r["kri_green_max"], r["kri_yellow_max"]))

    def test_add_edit_review_close_and_reopen(self) -> None:
        st, res = self.add()
        self.assertEqual(st, 201, res)
        rid = res["id"]
        r = self.risk(rid)
        self.assertEqual((r["inherent_score"], r["residual_score"], r["appetite_threshold"], r["kri_status"]), (16, 8, 10, None))

        kri = {"kri_name": "Feed outages", "kri_unit": "per month", "kri_current": 1, "kri_green_max": 1, "kri_yellow_max": 3}
        self.assertEqual(self.act(rid, "update", kri)[0], 200)
        self.assertEqual(self.act(rid, "update", kri)[0], 400)  # Nothing changed.
        review = {"residual_likelihood": 3, "residual_impact": 4, "kri_current": 5, "next_review_date": utc_offset_date(30), "note": "Two outages"}
        self.assertEqual(self.act(rid, "review", review)[0], 200)
        r = self.risk(rid)
        self.assertEqual((r["residual_score"], r["over_appetite"], r["kri_status"], r["title"]), (12, True, "red", NEW_RISK["title"]))
        self.assertIsNotNone(r["last_reviewed_at"])

        open_before = self.request_json("GET", "/api/dashboard")[1]["risk_summary"]["total"]
        self.assertEqual(self.act(rid, "close", {"reason": "Done"})[0], 403)  # Priya Nair owns it.
        self.assertEqual(self.act(rid, "close", {"reason": " "}, "compliance")[0], 400)
        self.assertEqual(self.act(rid, "close", {"reason": "Feed retired"}, "compliance")[0], 200)
        self.assertEqual(self.request_json("GET", "/api/dashboard")[1]["risk_summary"]["total"], open_before - 1)
        self.assertEqual(self.act(rid, "update", {"title": "x"})[0], 409)
        self.assertEqual(self.act(rid, "reopen", {"reason": "Feed is back"})[0], 200)

        history = self.request_json("GET", f"/api/risks/{rid}/history")[1]["history"]
        self.assertEqual([h["event"] for h in history], ["reopened", "closed", "reviewed", "changed", "added"])
        self.assertEqual((history[2]["actor"], history[2]["note"], history[2]["residual_score"]), ("Priya Nair", "Two outages", 12))
        self.assertTrue(verify_audit_chain(self.conn)["verified"])
        logged = [r[0] for r in self.conn.execute("SELECT action FROM audit_log WHERE object_id = ? ORDER BY seq", (rid,))]
        self.assertEqual(logged, ["RISK_ADDED", "RISK_CHANGED", "RISK_REVIEWED", "RISK_CLOSED", "RISK_REOPENED"])

    def test_invalid_risks_are_refused_and_nothing_is_saved(self) -> None:
        count = lambda: self.conn.execute("SELECT COUNT(*) FROM risks_kris").fetchone()[0]
        before = count()
        for changes in (
            {"title": " "}, {"owner": ""}, {"category": ""}, {"preplanned_action": ""}, {"inherent_impact": ""}, {"residual_impact": 6},
            {"residual_likelihood": 5, "residual_impact": 5}, {"appetite_threshold": 26}, {"treatment": "ignore"},
            {"next_review_date": ""}, {"next_review_date": "2020-01-01"}, {"control_ids": ["CTL-NONE"]}, {"control_ids": "CTL-A04-01"},
            {"kri_name": "Outages", "kri_current": 1}, {"kri_name": "Outages", "kri_current": "many", "kri_green_max": 1, "kri_yellow_max": 2},
        ):
            self.assertEqual(self.add(**changes)[0], 400, changes)
        self.assertEqual(count(), before)
        self.assertEqual(self.act("RSK-NONE", "close", {"reason": "x"})[0], 404)
        self.assertEqual(self.request_json("GET", "/api/risks/RSK-NONE/history")[0], 404)

    def test_appetite_and_acceptance_need_authority(self) -> None:
        self.assertEqual(self.add(appetite_threshold=11)[0], 403)
        self.assertEqual(self.add("compliance", appetite_threshold=11)[0], 201)
        high = {"residual_likelihood": 4, "residual_impact": 4, "treatment": "accept"}
        self.assertEqual(self.add(**high)[0], 403)
        self.assertEqual(self.add("compliance", **high)[0], 403)
        rid = self.add("executive", **high)[1]["id"]

        self.assertEqual(self.act(rid, "update", {"title": "New title"})[0], 200)  # The accepted level is unchanged.
        self.assertEqual(self.act(rid, "update", {"appetite_threshold": 9})[0], 403)
        self.assertEqual(self.act(rid, "update", {"appetite_threshold": 12})[0], 403)

        rid = self.add(treatment="accept")[1]["id"]  # Within appetite, so the owner may accept it.
        worse = {"residual_likelihood": 4, "residual_impact": 4, "next_review_date": utc_offset_date(30), "note": "Worse"}
        self.assertEqual(self.act(rid, "review", worse)[0], 403)
        self.assertEqual(self.act(rid, "review", worse, "executive")[0], 200)

    def test_default_appetite_comes_from_compliance_config(self) -> None:
        self.conn.execute("""UPDATE compliance_framework_config SET settings_json = '{"default_appetite_max": 6}' WHERE item_code = 'ASM-RISK'""")
        self.conn.commit()
        self.assertEqual(self.risk(self.add()[1]["id"])["appetite_threshold"], 6)

    def test_internal_audit_can_read_but_not_change(self) -> None:
        self.assertEqual(self.request_json("GET", "/api/risks/RSK-001/history", role="auditor")[0], 200)
        self.assertEqual(self.add("auditor")[0], 403)
        for action in ("update", "review", "close", "reopen"):
            self.assertEqual(self.act("RSK-001", action, {"reason": "x"}, "auditor")[0], 403)
        pack = self.request_json("GET", "/api/assurance/audit-pack?format=json", role="auditor")[1]
        self.assertEqual(len(pack["risks_kris"]), 10)
