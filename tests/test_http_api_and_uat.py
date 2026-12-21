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
