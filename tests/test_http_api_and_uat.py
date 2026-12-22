"""End-to-End HTTP API, Obligation Amendment, Bulk CSV Import, Breach Clock & 15-Scenario UAT Tests."""

from __future__ import annotations

import io
import zipfile

from tests.base import HttpApiTestCase


class TestHttpApiAndUat(HttpApiTestCase):
    def test_dashboard_search_and_openapi(self) -> None:
        st, dash = self.request_json("GET", "/api/dashboard")
        self.assertEqual(st, 200)
        self.assertGreater(dash["posture_score"], 50)
        self.assertEqual(len(dash["areas_summary"]), 10)

        st_s, search = self.request_json("GET", "/api/search?q=GDPR")
        self.assertEqual(st_s, 200)
        self.assertGreater(len(search["results"]), 0)

        st_o, spec = self.request_json("GET", "/api/openapi.json")
        self.assertEqual(st_o, 200)
        self.assertEqual(spec["openapi"], "3.1.0")

    def test_obligation_amendment_flags_mapped_controls_for_review(self) -> None:
        st, res = self.request_json(
            "POST",
            "/api/obligations/OBL-001/amend",
            {"change_summary": "Updated EDPB Guidelines 2026 on purpose limitation"},
            role="compliance",
        )
        self.assertEqual(st, 200)
        self.assertIn("CTL-A03-02", res["flagged_controls"])
        ctl = self.conn.execute("SELECT status FROM controls WHERE id = 'CTL-A03-02'").fetchone()
        self.assertEqual(ctl["status"], "review_required")

    def test_bulk_csv_obligation_import(self) -> None:
        csv_payload = (
            "id,title,source_document,clause,obligation_type,jurisdiction,owner\n"
            "OBL-CSV-1,DORA ICT Third-Party Data Resilience,Reg (EU) 2022/2554,Art. 28,regulatory,EU / EEA,Marcus Chen\n"
            "OBL-CSV-2,SOC 2 Type II Processing Integrity,AICPA TSC,PI1.2,standard,Global,Elena Vance\n"
        )
        st, res = self.request_json(
            "POST", "/api/obligations/bulk-import", {"csv": csv_payload}, role="compliance"
        )
        self.assertEqual(st, 201)
        self.assertEqual(res["imported_count"], 2)

    def test_personal_data_breach_starts_72h_clock(self) -> None:
        st, res = self.request_json(
            "POST",
            "/api/incidents",
            {
                "title": "Synthetic S3 Bucket Exposure",
                "personal_data_breach": True,
                "severity": "critical",
                "affected_records_est": 250,
            },
            role="dpo",
        )
        self.assertEqual(st, 201)
        self.assertIsNotNone(res["incident"]["authority_deadline"])

    def test_audit_pack_zip_download_and_all_15_uat_scenarios(self) -> None:
        st_zip, payload, content_type = self.request_raw("/api/assurance/audit-pack?format=zip&period=2026-Q4", role="auditor")
        self.assertEqual(st_zip, 200)
        self.assertEqual(content_type, "application/zip")
        with zipfile.ZipFile(io.BytesIO(payload), "r") as zf:
            self.assertIn("manifest.json", zf.namelist())

        st_uat, uat = self.request_json("POST", "/api/uat/run", {}, role="compliance")
        self.assertEqual(st_uat, 200)
        self.assertEqual(uat["total"], 15)
        self.assertEqual(uat["passed"], 15, f"Failed UAT scenarios: {[s for s in uat['results'] if not s['passed']]}")

    def test_all_12_frontend_view_endpoints_return_expected_contracts(self) -> None:
        st, dash = self.request_json("GET", "/api/dashboard")
        self.assertEqual(st, 200)
        for key in (
            "overall_status",
            "controls_breakdown",
            "gate_summary",
            "issues_breakdown",
            "risk_summary",
            "element_status",
            "framework_coverage",
            "posture_trend",
            "action_queue",
            "integrations_summary",
        ):
            self.assertIn(key, dash)
        self.assertGreaterEqual(len(dash["posture_trend"]), 2)
        self.assertIn("history", dash["measures_snapshot"][0])

        st, edp = self.request_json("GET", "/api/edp-areas")
        self.assertEqual(st, 200)
        self.assertEqual(len(edp["elements"]), 45)
        self.assertGreaterEqual(len(edp["assets"]), 10)
        self.assertGreaterEqual(len(edp["ropa"]), 4)
        self.assertGreaterEqual(len(edp["lineage_edges"]), 6)

        st, obls = self.request_json("GET", "/api/obligations")
        self.assertEqual(st, 200)
        self.assertIn("legal_entities", obls["filter_options"])
        self.assertIn("domains", obls["filter_options"])
        self.assertIn("roles", obls["filter_options"])

        st, ctls = self.request_json("GET", "/api/controls")
        self.assertEqual(st, 200)
        self.assertTrue(all(isinstance(x, str) for x in ctls["orphan_controls"]))
        self.assertIn("mapped_obligations", ctls["controls"][0])
        self.assertIn("evidence_count", ctls["controls"][0])

        st, pol = self.request_json("GET", "/api/policies")
        self.assertEqual(st, 200)
        self.assertIn("gate_decisions", pol)

        st, mon = self.request_json("GET", "/api/monitoring")
        self.assertEqual(st, 200)
        self.assertIn("measures", mon)
        self.assertIn("control_tests", mon)

        st, evd = self.request_json("GET", "/api/evidence")
        self.assertEqual(st, 200)
        self.assertIn("stale_count", evd)

        st, exc = self.request_json("GET", "/api/exceptions")
        self.assertEqual(st, 200)
        self.assertIn("exceptions", exc)

        st, iss = self.request_json("GET", "/api/issues")
        self.assertEqual(st, 200)
        self.assertIn("is_overdue", iss["issues"][0])

        st, rsk = self.request_json("GET", "/api/risks-incidents")
        self.assertEqual(st, 200)
        self.assertIn("risks", rsk)
        self.assertIn("incidents", rsk)

        st, asr = self.request_json("GET", "/api/assurance")
        self.assertEqual(st, 200)
        self.assertIn("auditor_findings", asr)
        self.assertIn("maturity", asr)

        st, gov = self.request_json("GET", "/api/governance")
        self.assertEqual(st, 200)
        self.assertIn("audit_log", gov)
        self.assertIn("chain_status", gov)

    def test_compliance_configuration_pillars_crud_and_rbac(self) -> None:
        st, cfg = self.request_json("GET", "/api/compliance-config")
        self.assertEqual(st, 200)
        self.assertEqual(cfg["summary"]["pillar_count"], 3)
        self.assertEqual(cfg["summary"]["domain_count"], 12)
        pillar_codes = [p["code"] for p in cfg["pillars"]]
        self.assertEqual(pillar_codes, ["A", "B", "C"])
        domain_names = [d["name"] for p in cfg["pillars"] for d in p["domains"]]
        self.assertEqual(
            domain_names,
            [
                "Regulatory requirements",
                "Industry standards",
                "Contractual obligations",
                "Enterprise policies",
                "Data governance standards",
                "Security standards",
                "Operational procedures",
                "Risk assessment",
                "Control assessment",
                "Internal and external audits",
                "Evidence management",
                "Remediation and monitoring",
            ],
        )

        # Toggle an item off and back on
        first_id = cfg["items"][0]["id"]
        st_tog, res_tog = self.request_json("POST", f"/api/compliance-config/{first_id}/toggle", {}, role="compliance")
        self.assertEqual(st_tog, 200)
        self.assertFalse(res_tog["item"]["enabled"])
        self.assertEqual(res_tog["item"]["enforcement_mode"], "disabled")

        # Update parameters and re-enable
        st_upd, res_upd = self.request_json(
            "POST",
            f"/api/compliance-config/{first_id}/update",
            {"enforcement_mode": "enforced", "enabled": True, "settings": {"breach_clock_hours": 48, "dpia_mandatory": True}},
            role="compliance",
        )
        self.assertEqual(st_upd, 200)
        self.assertTrue(res_upd["item"]["enabled"])
        self.assertEqual(res_upd["item"]["settings"]["breach_clock_hours"], 48)

        # Create a custom rule under Pillar A
        st_add, res_add = self.request_json(
            "POST",
            "/api/compliance-config",
            {
                "pillar_code": "A",
                "domain_key": "regulatory_requirements",
                "item_code": "REG-DORA",
                "name": "EU DORA Operational Resilience",
                "description": "ICT third-party and operational resilience testing baseline.",
                "enforcement_mode": "advisory",
                "settings": {"rto_hours": 4},
            },
            role="compliance",
        )
        self.assertEqual(st_add, 201)
        self.assertEqual(res_add["item"]["item_code"], "REG-DORA")

        # 3rd-line auditor must be blocked (403) from mutating compliance configuration
        st_aud, _ = self.request_json("POST", f"/api/compliance-config/{first_id}/toggle", {}, role="auditor")
        self.assertEqual(st_aud, 403)
