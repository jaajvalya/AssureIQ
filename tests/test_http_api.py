"""End-to-End HTTP API, Obligation Amendment, Bulk CSV Import, Breach Clock & Audit Pack Tests."""

from __future__ import annotations

import io
import zipfile

from tests.base import HttpApiTestCase


class TestHttpApi(HttpApiTestCase):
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

    def test_audit_pack_zip_download(self) -> None:
        st_zip, payload, content_type = self.request_raw("/api/assurance/audit-pack?format=zip&period=2026-Q4", role="auditor")
        self.assertEqual(st_zip, 200)
        self.assertEqual(content_type, "application/zip")
        with zipfile.ZipFile(io.BytesIO(payload), "r") as zf:
            self.assertIn("manifest.json", zf.namelist())

    def test_overview_rates_obligations_by_their_weakest_control(self) -> None:
        def readiness() -> dict[str, str]:
            return {o["id"]: o["readiness"] for o in self.request_json("GET", "/api/overview")[1]["compliance"]["obligations"]}

        before = readiness()
        self.assertEqual((before["OBL-016"], before["OBL-008"], before["OBL-012"]), ("gap", "at_risk", "watch"))
        self.assertEqual(next(iter(before)), "OBL-016")  # Worst first.
        self.conn.execute("UPDATE controls SET effectiveness = 'effective'")
        self.conn.commit()
        self.assertEqual(readiness()["OBL-008"], "on_track")
        self.conn.execute("UPDATE controls SET status = 'retired'")
        self.conn.commit()
        self.assertEqual(set(readiness().values()), {"gap"})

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
            "action_queue",
            "integrations_summary",
        ):
            self.assertIn(key, dash)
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

        st, rsk = self.request_json("GET", "/api/risks")
        self.assertEqual(st, 200)
        self.assertIn("review_overdue", rsk["risks"][0])

        st, inc = self.request_json("GET", "/api/incidents")
        self.assertEqual(st, 200)
        self.assertIn("incidents", inc)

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

    def test_admin_iam_personas_groups_users_roles_and_rbac(self) -> None:
        st, adm = self.request_json("GET", "/api/admin")
        self.assertEqual(st, 200)
        self.assertGreaterEqual(adm["summary"]["personas_total"], 5)
        self.assertGreaterEqual(adm["summary"]["groups_total"], 6)
        self.assertGreaterEqual(adm["summary"]["users_total"], 8)
        self.assertGreaterEqual(adm["summary"]["roles_total"], 6)

        # 4. Create custom RBAC Role
        st_r, res_r = self.request_json(
            "POST",
            "/api/admin/roles",
            {
                "code": "ROLE-STEWARD",
                "name": "Regional Data Steward",
                "line_of_defense": "First Line",
                "description": "Manages regional catalog metadata and evidence.",
                "permissions": ["dashboard:read", "evidence:write"],
            },
            role="compliance",
        )
        self.assertEqual(st_r, 201)
        role_id = res_r["id"]

        # 1. Create custom Persona linked to the new role
        st_p, res_p = self.request_json(
            "POST",
            "/api/admin/personas",
            {
                "key": "regional_steward",
                "name": "Regional Steward",
                "title": "EU Domain Data Steward",
                "line_of_defense": "First Line",
                "default_role_id": role_id,
                "landing_route": "edp-areas",
            },
            role="compliance",
        )
        self.assertEqual(st_p, 201)
        persona_id = res_p["id"]

        # 2. Create User Group
        st_g, res_g = self.request_json(
            "POST",
            "/api/admin/groups",
            {
                "code": "GRP-EU-STEW",
                "name": "EU Data Stewards",
                "group_type": "Domain",
                "default_role_id": role_id,
                "edp_scope": "A01, A07",
            },
            role="compliance",
        )
        self.assertEqual(st_g, 201)
        group_id = res_g["id"]

        # 3. Provision User assigned to Persona, Role, and Group
        st_u, res_u = self.request_json(
            "POST",
            "/api/admin/users",
            {
                "full_name": "Meera Krishnan",
                "email": "meera.krishnan@pramaan.io",
                "job_title": "EU Data Steward",
                "department": "Customer & Warranty",
                "persona_id": persona_id,
                "role_id": role_id,
                "group_ids": [group_id],
            },
            role="compliance",
        )
        self.assertEqual(st_u, 201)
        user_id = res_u["id"]

        # Verify directory reflects the full linkage
        st2, adm2 = self.request_json("GET", "/api/admin")
        self.assertEqual(st2, 200)
        created_user = next(u for u in adm2["users"] if u["id"] == user_id)
        self.assertEqual(created_user["role_name"], "Regional Data Steward")
        self.assertEqual(created_user["persona_name"], "Regional Steward")
        self.assertIn(group_id, created_user["group_ids"])

        # 3rd-line auditor must be blocked (403) from Admin IAM mutations
        st_aud, _ = self.request_json(
            "POST",
            f"/api/admin/users/{user_id}/update",
            {"status": "suspended"},
            role="auditor",
        )
        self.assertEqual(st_aud, 403)

    def test_edp_governance_controls_councils_domains_decisions_and_rbac(self) -> None:
        st, gov = self.request_json("GET", "/api/edp-governance")
        self.assertEqual(st, 200)
        self.assertEqual(gov["summary"]["governance_controls_total"], 8)
        self.assertEqual(gov["summary"]["councils_total"], 4)
        self.assertEqual(gov["summary"]["domains_total"], 6)
        self.assertEqual(gov["summary"]["decisions_total"], 5)

        # Create a new EDP Governance Control
        st_c, res_c = self.request_json(
            "POST",
            "/api/edp-governance/controls",
            {
                "title": "Data Product Deprecation & Consumer Notice Gate",
                "objective": "Require 30-day advance consumer notice before retiring certified EDP data products.",
                "governance_pillar": "Lifecycle",
                "platform_area": "A08",
                "nature": "preventive",
                "automation_level": "semi-automated",
                "owner": "Elena Vance",
                "frequency": "Per Release",
                "obligation_ids": ["OBL-012"],
                "framework": "ISO/IEC 38505-1:2026",
                "clause_id": "Clause 6.4",
            },
            role="compliance",
        )
        self.assertEqual(st_c, 201)
        new_ctl_id = res_c["id"]
        self.assertEqual(res_c["control"]["control_category"], "governance")
        self.assertEqual(res_c["control"]["governance_pillar"], "Lifecycle")

        # Confirm new governance control appears in both /api/edp-governance and /api/controls
        st_g2, gov2 = self.request_json("GET", "/api/edp-governance")
        self.assertEqual(st_g2, 200)
        self.assertIn(new_ctl_id, [c["id"] for c in gov2["governance_controls"]])
        st_all, all_ctls = self.request_json("GET", "/api/controls")
        self.assertEqual(st_all, 200)
        self.assertIn(new_ctl_id, [c["id"] for c in all_ctls["controls"]])

        # Create a Council, update Domain stewardship, and record a Decision
        st_cnc, res_cnc = self.request_json(
            "POST",
            "/api/edp-governance/councils",
            {
                "code": "EDP-CAB",
                "name": "EDP Schema Change Advisory Board",
                "chair": "Priya Nair",
                "cadence": "Weekly",
                "edp_scope": "A03, A04, A10",
            },
            role="compliance",
        )
        self.assertEqual(st_cnc, 201)

        st_dom, res_dom = self.request_json(
            "POST",
            "/api/edp-governance/domains/DOM-006/update",
            {
                "data_owner": "Priya Nair",
                "data_steward": "Ananya Rao",
                "certification_status": "provisional",
                "attest_now": True,
            },
            role="compliance",
        )
        self.assertEqual(st_dom, 200)
        self.assertEqual(res_dom["certification_status"], "provisional")

        st_dec, res_dec = self.request_json(
            "POST",
            "/api/edp-governance/decisions",
            {
                "council_id": res_cnc["id"],
                "title": "Mandate 30-day deprecation window for certified gold marts",
                "decision_type": "Policy Charter",
                "edp_area": "A08",
                "status": "approved",
            },
            role="compliance",
        )
        self.assertEqual(st_dec, 201)

        # 3rd-line auditor must be blocked (403) from mutating EDP Governance
        st_aud, _ = self.request_json(
            "POST",
            "/api/edp-governance/controls",
            {"title": "Unauthorized Auditor Control", "governance_pillar": "Evaluate"},
            role="auditor",
        )
        self.assertEqual(st_aud, 403)
