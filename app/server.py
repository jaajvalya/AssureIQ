"""AssureIQ — Enterprise Data Platform Compliance Engine HTTP Server.

Zero-external-dependency Python 3 ThreadingHTTPServer serving:
- Full REST API for Modules M01–M15 & EDP Areas A01–A10
- OpenAPI 3.1 spec at /api/openapi.json
- Downloadable Audit Pack ZIP/JSON at /api/assurance/audit-pack
- Static SPA frontend from app/static/
"""

from __future__ import annotations

import csv
import io
import json
import mimetypes
import os
import sys
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

# Ensure repo root is on sys.path when invoked as `python3 app/server.py`
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.db import (
    append_audit_log,
    get_conn,
    row_to_dict,
    rows_to_list,
    sha256_hex,
    utc_now_iso,
    verify_audit_chain,
)
from app.engine import (
    PERSONAS,
    ComplianceError,
    build_audit_pack_dict,
    build_audit_pack_zip,
    evaluate_policy,
    expire_stale_waivers,
    get_persona,
    invoke_break_glass,
    recompute_measure,
    require_management_write,
    run_control_test,
    run_uat_verification_suite,
    traverse_lineage_impact,
    verify_evidence_integrity,
)
from app.openapi import build_openapi_spec
from app.seed import seed_database

STATIC_DIR = Path(__file__).resolve().parent / "static"


class AssureIQHandler(BaseHTTPRequestHandler):
    server_version = "AssureIQ-Compliance/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if os.environ.get("ASSUREIQ_QUIET") != "1":
            super().log_message(format, *args)

    def _send_json(self, data: Any, status: int = 200) -> None:
        raw = json.dumps(data, indent=None).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, data: bytes, content_type: str, filename: str | None = None) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            return json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError as exc:
            raise ComplianceError(f"Invalid JSON body: {exc}") from exc

    def _persona(self) -> dict[str, Any]:
        return get_persona(self.headers.get("X-AssureIQ-Role"))

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Allow", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        if path.startswith("/api/"):
            conn = get_conn()
            try:
                self._route_get(conn, path, qs)
            except ComplianceError as err:
                self._send_json({"error": err.message, "code": err.code}, err.status_code)
            except Exception as exc:
                traceback.print_exc()
                self._send_json({"error": str(exc), "code": "INTERNAL_ERROR"}, 500)
            finally:
                conn.close()
            return

        self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        conn = get_conn()
        try:
            body = self._read_json()
            self._route_post(conn, path, body)
        except ComplianceError as err:
            self._send_json({"error": err.message, "code": err.code}, err.status_code)
        except Exception as exc:
            traceback.print_exc()
            self._send_json({"error": str(exc), "code": "INTERNAL_ERROR"}, 500)
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # STATIC FILE SERVER
    # ------------------------------------------------------------------
    def _serve_static(self, req_path: str) -> None:
        clean = req_path.lstrip("/") or "index.html"
        target = (STATIC_DIR / clean).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.exists() or target.is_dir():
            target = STATIC_DIR / "index.html"
        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    # ------------------------------------------------------------------
    # GET ROUTES
    # ------------------------------------------------------------------
    def _route_get(self, conn: Any, path: str, qs: dict[str, str]) -> None:
        if path == "/api/openapi.json":
            self._send_json(build_openapi_spec())
            return

        if path == "/api/personas":
            self._send_json({"personas": list(PERSONAS.values()), "active": self._persona()})
            return

        if path == "/api/dashboard":
            expire_stale_waivers(conn)
            conn.commit()
            obligations = rows_to_list(conn.execute("SELECT * FROM obligations").fetchall())
            controls = rows_to_list(conn.execute("SELECT * FROM controls").fetchall())
            maps = rows_to_list(conn.execute("SELECT * FROM control_obligation_map").fetchall())
            evidence = rows_to_list(conn.execute("SELECT * FROM evidence").fetchall())
            exceptions = rows_to_list(conn.execute("SELECT * FROM exceptions").fetchall())
            issues = rows_to_list(conn.execute("SELECT * FROM issues").fetchall())
            risks = rows_to_list(conn.execute("SELECT * FROM risks_kris").fetchall())
            incidents = rows_to_list(conn.execute("SELECT * FROM incidents").fetchall())
            measures = rows_to_list(conn.execute("SELECT * FROM measures").fetchall())
            elements = rows_to_list(conn.execute("SELECT * FROM edp_area_elements").fetchall())
            decisions = rows_to_list(conn.execute("SELECT * FROM gate_decisions ORDER BY timestamp DESC LIMIT 12").fetchall())
            board_reports = rows_to_list(conn.execute("SELECT * FROM board_reports ORDER BY generated_at DESC").fetchall())
            maturity = rows_to_list(conn.execute("SELECT * FROM maturity_assessments ORDER BY area_code ASC").fetchall())

            mapped_obls = {m["obligation_id"] for m in maps}
            mapped_ctls = {m["control_id"] for m in maps}
            effective_ctls = [c for c in controls if c["effectiveness"] == "effective"]
            automated_ctls = [c for c in controls if c["automation_level"] == "automated"]
            stale_evd = [e for e in evidence if e["status"] == "stale"]
            open_issues = [i for i in issues if i["status"] != "closed"]
            active_waivers = [e for e in exceptions if e["status"] == "approved"]
            pending_waivers = [e for e in exceptions if e["status"] == "pending"]
            active_breaches = [i for i in incidents if i["personal_data_breach"] == 1 and i["status"] != "closed"]

            # Compute per-area posture scores across A01–A10
            area_map: dict[str, dict[str, Any]] = {}
            for el in elements:
                code = el["area_code"]
                if code not in area_map:
                    area_map[code] = {"area_code": code, "area_name": el["area_name"], "scores": [], "compliant": 0, "attention": 0, "non_compliant": 0, "element_count": 0}
                area_map[code]["scores"].append(el["score"])
                area_map[code][el["status"]] += 1
                area_map[code]["element_count"] += 1
            areas_summary = []
            for code in sorted(area_map.keys()):
                a = area_map[code]
                avg = round(sum(a["scores"]) / len(a["scores"]), 1)
                areas_summary.append({
                    "area_code": code,
                    "area_name": a["area_name"],
                    "score": avg,
                    "element_count": a["element_count"],
                    "compliant": a["compliant"],
                    "attention": a["attention"],
                    "non_compliant": a["non_compliant"],
                })

            overall_posture = round(sum(a["score"] for a in areas_summary) / max(1, len(areas_summary)), 1)

            # Posture by obligation type
            obl_by_type: dict[str, dict[str, int]] = {}
            for o in obligations:
                t = o["obligation_type"]
                obl_by_type.setdefault(t, {"total": 0, "mapped": 0})
                obl_by_type[t]["total"] += 1
                if o["id"] in mapped_obls:
                    obl_by_type[t]["mapped"] += 1

            self._send_json({
                "posture_score": overall_posture,
                "kpis": {
                    "total_obligations": len(obligations),
                    "obligation_coverage_pct": round(len(mapped_obls) / max(1, len(obligations)) * 100, 1),
                    "unmapped_obligations": len(obligations) - len(mapped_obls),
                    "total_controls": len(controls),
                    "effective_controls": len(effective_ctls),
                    "control_effectiveness_pct": round(len(effective_ctls) / max(1, len(controls)) * 100, 1),
                    "automated_controls_pct": round(len(automated_ctls) / max(1, len(controls)) * 100, 1),
                    "orphan_controls": len(controls) - len(mapped_ctls),
                    "evidence_total": len(evidence),
                    "stale_evidence": len(stale_evd),
                    "open_issues": len(open_issues),
                    "critical_issues": len([i for i in open_issues if i["severity"] == "critical"]),
                    "active_waivers": len(active_waivers),
                    "pending_waivers": len(pending_waivers),
                    "red_kris": len([r for r in risks if r["kri_status"] == "red"]),
                    "active_breach_clocks": len(active_breaches),
                },
                "areas_summary": areas_summary,
                "obligations_by_type": obl_by_type,
                "recent_decisions": decisions,
                "top_risks": risks,
                "active_breaches": active_breaches,
                "measures_snapshot": measures[:6],
                "maturity": maturity,
                "board_reports": board_reports,
                "chain_status": verify_audit_chain(conn),
            })
            return

        if path == "/api/search":
            q = (qs.get("q") or "").strip().lower()
            if not q:
                self._send_json({"results": []})
                return
            like = f"%{q}%"
            results: list[dict[str, Any]] = []
            for r in conn.execute("SELECT id, title, source_document AS subtitle FROM obligations WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? OR LOWER(source_document) LIKE ? LIMIT 6", (like, like, like)):
                results.append({"type": "Obligation", "route": "obligations", "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
            for r in conn.execute("SELECT id, title, platform_area AS subtitle FROM controls WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? OR LOWER(objective) LIKE ? LIMIT 6", (like, like, like)):
                results.append({"type": "Control", "route": "controls", "id": r["id"], "title": r["title"], "subtitle": f"Area {r['subtitle']}"})
            for r in conn.execute("SELECT id, name AS title, enforcement_points AS subtitle FROM policies WHERE LOWER(id) LIKE ? OR LOWER(name) LIKE ? LIMIT 6", (like, like)):
                results.append({"type": "Policy", "route": "policies", "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
            for r in conn.execute("SELECT id, name AS title, urn AS subtitle FROM assets WHERE LOWER(id) LIKE ? OR LOWER(name) LIKE ? OR LOWER(classification_tags) LIKE ? LIMIT 6", (like, like, like)):
                results.append({"type": "Asset", "route": "edp-areas", "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
            for r in conn.execute("SELECT id, title, status AS subtitle FROM issues WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", (like, like)):
                results.append({"type": "Issue", "route": "issues", "id": r["id"], "title": r["title"], "subtitle": f"Status: {r['subtitle']}"})
            for r in conn.execute("SELECT id, title, evidence_type AS subtitle FROM evidence WHERE LOWER(id) LIKE ? OR LOWER(title) LIKE ? LIMIT 6", (like, like)):
                results.append({"type": "Evidence", "route": "evidence", "id": r["id"], "title": r["title"], "subtitle": r["subtitle"]})
            self._send_json({"results": results[:20]})
            return

        if path == "/api/obligations":
            obls = rows_to_list(conn.execute("SELECT * FROM obligations ORDER BY id ASC").fetchall())
            apps = rows_to_list(conn.execute("SELECT * FROM applicability").fetchall())
            maps = rows_to_list(conn.execute("SELECT * FROM control_obligation_map").fetchall())
            vers = rows_to_list(conn.execute("SELECT * FROM obligation_versions ORDER BY id DESC").fetchall())
            contracts = rows_to_list(conn.execute("SELECT * FROM contract_obligations ORDER BY expiry_date ASC").fetchall())

            # Optional applicability filter (FR-002)
            f_entity = qs.get("legal_entity")
            f_domain = qs.get("domain")
            f_role = qs.get("role")
            f_type = qs.get("type")

            if f_entity or f_domain or f_role:
                matching_ids = set()
                for a in apps:
                    if f_entity and a["legal_entity"] != f_entity:
                        continue
                    if f_domain and a["domain"] != f_domain:
                        continue
                    if f_role and a["role"] != f_role:
                        continue
                    matching_ids.add(a["obligation_id"])
                obls = [o for o in obls if o["id"] in matching_ids]

            if f_type:
                obls = [o for o in obls if o["obligation_type"] == f_type]

            for o in obls:
                o["mapped_controls"] = [m for m in maps if m["obligation_id"] == o["id"]]
                o["applicability"] = [a for a in apps if a["obligation_id"] == o["id"]]
                o["version_history"] = [v for v in vers if v["obligation_id"] == o["id"]]

            self._send_json({
                "obligations": obls,
                "contracts": contracts,
                "filter_options": {
                    "legal_entities": sorted({a["legal_entity"] for a in apps}),
                    "domains": sorted({a["domain"] for a in apps}),
                    "roles": sorted({a["role"] for a in apps}),
                },
            })
            return

        if path == "/api/controls":
            ctls = rows_to_list(conn.execute("SELECT * FROM controls ORDER BY id ASC").fetchall())
            maps = rows_to_list(conn.execute("SELECT * FROM control_obligation_map").fetchall())
            refs = rows_to_list(conn.execute("SELECT * FROM framework_refs").fetchall())
            obls = rows_to_list(conn.execute("SELECT id, title, obligation_type, clause FROM obligations").fetchall())
            evds = rows_to_list(conn.execute("SELECT id, control_id, status FROM evidence").fetchall())

            obl_by_id = {o["id"]: o for o in obls}
            mapped_obls = {m["obligation_id"] for m in maps}
            mapped_ctls = {m["control_id"] for m in maps}

            for c in ctls:
                c["mapped_obligations"] = [
                    {**m, "obligation_title": obl_by_id.get(m["obligation_id"], {}).get("title", "")}
                    for m in maps if m["control_id"] == c["id"]
                ]
                c["framework_refs"] = [r for r in refs if r["control_id"] == c["id"]]
                c["evidence_count"] = len([e for e in evds if e["control_id"] == c["id"]])

            self._send_json({
                "controls": ctls,
                "unmapped_obligations": [o for o in obls if o["id"] not in mapped_obls],
                "orphan_controls": [c["id"] for c in ctls if c["id"] not in mapped_ctls],
                "all_obligations": obls,
            })
            return

        if path == "/api/policies":
            policies = rows_to_list(conn.execute("SELECT * FROM policies ORDER BY id ASC").fetchall())
            decisions = rows_to_list(conn.execute("SELECT * FROM gate_decisions ORDER BY timestamp DESC LIMIT 50").fetchall())
            assets = rows_to_list(conn.execute("SELECT id, name, classification_tags, purpose_tags, residency, ai_context_approved, dq_score FROM assets").fetchall())
            self._send_json({"policies": policies, "gate_decisions": decisions, "assets": assets})
            return

        if path == "/api/monitoring":
            tests = rows_to_list(conn.execute("SELECT * FROM control_tests ORDER BY tested_at DESC").fetchall())
            controls = rows_to_list(conn.execute("SELECT id, title, automation_level, frequency, owner, effectiveness, platform_area, last_tested_at FROM controls ORDER BY id ASC").fetchall())
            measures = rows_to_list(conn.execute("SELECT * FROM measures ORDER BY id ASC").fetchall())
            vals = rows_to_list(conn.execute("SELECT * FROM measure_values ORDER BY period ASC").fetchall())
            for m in measures:
                m["history"] = [v for v in vals if v["measure_id"] == m["id"]]
            self._send_json({"control_tests": tests, "controls": controls, "measures": measures})
            return

        if path == "/api/evidence":
            evds = rows_to_list(conn.execute("SELECT * FROM evidence ORDER BY collected_at DESC").fetchall())
            controls = rows_to_list(conn.execute("SELECT id, title, frequency FROM controls").fetchall())
            ctl_map = {c["id"]: c for c in controls}
            for e in evds:
                e["control_title"] = ctl_map.get(e["control_id"], {}).get("title", "")
            stale_ctls = [e["control_id"] for e in evds if e["status"] == "stale"]
            self._send_json({"evidence": evds, "stale_count": len(stale_ctls), "controls": controls})
            return

        if path == "/api/exceptions":
            expire_stale_waivers(conn)
            conn.commit()
            excs = rows_to_list(conn.execute("SELECT * FROM exceptions ORDER BY created_at DESC").fetchall())
            controls = rows_to_list(conn.execute("SELECT id, title FROM controls").fetchall())
            policies = rows_to_list(conn.execute("SELECT id, name, control_id FROM policies").fetchall())
            self._send_json({"exceptions": excs, "controls": controls, "policies": policies})
            return

        if path == "/api/issues":
            issues = rows_to_list(conn.execute("SELECT * FROM issues ORDER BY CASE severity WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END, due_date ASC").fetchall())
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            for i in issues:
                i["is_overdue"] = (i["status"] != "closed") and (i["due_date"] < today)
            evidence = rows_to_list(conn.execute("SELECT id, title, control_id FROM evidence ORDER BY collected_at DESC").fetchall())
            controls = rows_to_list(conn.execute("SELECT id, title, platform_area FROM controls").fetchall())
            self._send_json({"issues": issues, "evidence": evidence, "controls": controls})
            return

        if path == "/api/risks-incidents":
            risks = rows_to_list(conn.execute("SELECT * FROM risks_kris ORDER BY CASE kri_status WHEN 'red' THEN 1 WHEN 'yellow' THEN 2 ELSE 3 END").fetchall())
            incidents = rows_to_list(conn.execute("SELECT * FROM incidents ORDER BY awareness_time DESC").fetchall())
            assets = rows_to_list(conn.execute("SELECT id, name, domain, classification_tags FROM assets").fetchall())
            # Enrich each incident with downstream lineage impact count
            for inc in incidents:
                first_asset = inc["affected_assets"].split(",")[0].strip()
                try:
                    imp = traverse_lineage_impact(conn, first_asset)
                    inc["lineage_impact"] = imp
                except ComplianceError:
                    inc["lineage_impact"] = {"downstream_count": 0, "downstream_assets": []}
            self._send_json({"risks": risks, "incidents": incidents, "assets": assets})
            return

        if path == "/api/edp-areas":
            elements = rows_to_list(conn.execute("SELECT * FROM edp_area_elements ORDER BY area_code, id").fetchall())
            assets = rows_to_list(conn.execute("SELECT * FROM assets ORDER BY id").fetchall())
            edges = rows_to_list(conn.execute("SELECT * FROM lineage_edges").fetchall())
            ropa = rows_to_list(conn.execute("SELECT * FROM ropa_activities").fetchall())
            measures = rows_to_list(conn.execute("SELECT id, name, platform_area, current_value, unit, final_target, status, measure_type FROM measures").fetchall())
            self._send_json({"elements": elements, "assets": assets, "lineage_edges": edges, "ropa": ropa, "measures": measures})
            return

        if path.startswith("/api/assets/") and path.endswith("/impact"):
            asset_id = path.split("/")[3]
            self._send_json(traverse_lineage_impact(conn, asset_id))
            return

        if path == "/api/assurance":
            findings = rows_to_list(conn.execute("SELECT * FROM auditor_findings ORDER BY recorded_at DESC").fetchall())
            maturity = rows_to_list(conn.execute("SELECT * FROM maturity_assessments ORDER BY area_code ASC").fetchall())
            controls = rows_to_list(conn.execute("SELECT id, title, platform_area, effectiveness FROM controls ORDER BY id ASC").fetchall())
            board_reports = rows_to_list(conn.execute("SELECT * FROM board_reports ORDER BY generated_at DESC").fetchall())
            self._send_json({
                "auditor_findings": findings,
                "maturity": maturity,
                "controls": controls,
                "board_reports": board_reports,
                "chain_status": verify_audit_chain(conn),
            })
            return

        if path == "/api/assurance/audit-pack":
            fmt = qs.get("format", "zip")
            scope = qs.get("scope", "ALL")
            period = qs.get("period", "2026-Q4")
            persona = self._persona()
            append_audit_log(
                conn, persona["name"], persona["role"], "AUDIT_PACK_EXPORTED",
                "audit_pack", f"{scope}:{period}", None, {"format": fmt},
            )
            conn.commit()
            if fmt == "json":
                self._send_json(build_audit_pack_dict(conn, scope, period))
            else:
                zbytes = build_audit_pack_zip(conn, scope, period)
                self._send_bytes(zbytes, "application/zip", f"AssureIQ_Audit_Pack_{period}.zip")
            return

        if path == "/api/governance":
            logs = rows_to_list(conn.execute("SELECT * FROM audit_log ORDER BY seq DESC LIMIT 100").fetchall())
            integrations = rows_to_list(conn.execute("SELECT * FROM integrations ORDER BY id ASC").fetchall())
            chain = verify_audit_chain(conn)
            raci = [
                {"activity": "Approve compliance policy & risk appetite", "Board": "A", "Exec/CDO": "R", "Data Owner": "C", "Steward": "I", "Engineer": "I", "2nd Line": "C", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Maintain obligations register (M01)", "Board": "I", "Exec/CDO": "A", "Data Owner": "C", "Steward": "I", "Engineer": "I", "2nd Line": "R", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Design controls & policies (M02/M03)", "Board": "I", "Exec/CDO": "A", "Data Owner": "R", "Steward": "C", "Engineer": "R", "2nd Line": "C", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Operate enforcement points (M04)", "Board": "—", "Exec/CDO": "I", "Data Owner": "A", "Steward": "C", "Engineer": "R", "2nd Line": "I", "DPO": "I", "Security": "C", "Internal Audit": "—"},
                {"activity": "Monitor controls & measures (M05/M06)", "Board": "I", "Exec/CDO": "I", "Data Owner": "A", "Steward": "R", "Engineer": "R", "2nd Line": "R", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Approve exceptions & waivers (M08)", "Board": "I", "Exec/CDO": "A (high)", "Data Owner": "R", "Steward": "I", "Engineer": "I", "2nd Line": "C", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Remediate issues & deficiencies (M09)", "Board": "I", "Exec/CDO": "I", "Data Owner": "A", "Steward": "R", "Engineer": "R", "2nd Line": "C", "DPO": "I", "Security": "C", "Internal Audit": "I"},
                {"activity": "Breach assessment & 72h notification (M11)", "Board": "I", "Exec/CDO": "A", "Data Owner": "C", "Steward": "I", "Engineer": "C", "2nd Line": "C", "DPO": "R", "Security": "R", "Internal Audit": "I"},
                {"activity": "Report compliance posture to Board (M12)", "Board": "I", "Exec/CDO": "A", "Data Owner": "C", "Steward": "—", "Engineer": "—", "2nd Line": "R", "DPO": "C", "Security": "C", "Internal Audit": "I"},
                {"activity": "Independent assurance (M13)", "Board": "I", "Exec/CDO": "I", "Data Owner": "I", "Steward": "I", "Engineer": "I", "2nd Line": "I", "DPO": "I", "Security": "I", "Internal Audit": "A/R"},
            ]
            self._send_json({"audit_log": logs, "chain_status": chain, "integrations": integrations, "raci": raci})
            return

        raise ComplianceError(f"Endpoint {path} not found", 404, "NOT_FOUND")

    # ------------------------------------------------------------------
    # POST ROUTES
    # ------------------------------------------------------------------
    def _route_post(self, conn: Any, path: str, body: dict[str, Any]) -> None:
        persona = self._persona()

        # M01: Create Obligation (FR-001)
        if path == "/api/obligations":
            require_management_write(persona, conn, "CREATE_OBLIGATION", "new")
            required = ["title", "source_document", "clause", "obligation_type", "jurisdiction", "effective_date", "applicability_criteria", "owner"]
            missing = [f for f in required if not str(body.get(f, "")).strip()]
            if missing:
                raise ComplianceError(f"Missing mandatory fields (FR-001): {', '.join(missing)}")
            now = utc_now_iso()
            obl_id = body.get("id") or f"OBL-{uuid.uuid4().hex[:4].upper()}"
            conn.execute(
                """INSERT INTO obligations (id, title, source_document, clause, obligation_type, jurisdiction,
                   effective_date, expiry_date, applicability_criteria, owner, version, status, summary,
                   amendment_notes, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', 'active', ?, '', ?, ?)""",
                (
                    obl_id, body["title"].strip(), body["source_document"].strip(), body["clause"].strip(),
                    body["obligation_type"].strip(), body["jurisdiction"].strip(), body["effective_date"].strip(),
                    body.get("expiry_date") or None, body["applicability_criteria"].strip(), body["owner"].strip(),
                    body.get("summary", "").strip(), now, now,
                ),
            )
            conn.execute(
                "INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at) VALUES (?, '1.0', 'Initial creation', ?, ?, ?)",
                (obl_id, body["effective_date"].strip(), persona["name"], now),
            )
            append_audit_log(conn, persona["name"], persona["role"], "OBLIGATION_CREATED", "obligation", obl_id, None, {"title": body["title"]})
            conn.commit()
            self._send_json({"id": obl_id, "status": "created"}, 201)
            return

        # M01: Amend Obligation & Flag Linked Controls for Review (FR-003, UAT-01)
        if path.startswith("/api/obligations/") and path.endswith("/amend"):
            obl_id = path.split("/")[3]
            require_management_write(persona, conn, "AMEND_OBLIGATION", obl_id)
            obl = conn.execute("SELECT * FROM obligations WHERE id = ?", (obl_id,)).fetchone()
            if not obl:
                raise ComplianceError("Obligation not found", 404)
            new_ver = str(body.get("version") or "").strip()
            summary = str(body.get("change_summary") or "").strip()
            eff_date = str(body.get("effective_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()
            if not new_ver or not summary:
                raise ComplianceError("New version and change_summary are required (FR-003).")
            now = utc_now_iso()
            conn.execute(
                "UPDATE obligations SET version = ?, status = 'amended', effective_date = ?, amendment_notes = ?, updated_at = ? WHERE id = ?",
                (new_ver, eff_date, summary, now, obl_id),
            )
            conn.execute(
                "INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at) VALUES (?, ?, ?, ?, ?, ?)",
                (obl_id, new_ver, summary, eff_date, persona["name"], now),
            )
            # Flag all linked controls as 'review_required' (FR-003, UAT-01)
            linked = rows_to_list(conn.execute("SELECT control_id FROM control_obligation_map WHERE obligation_id = ?", (obl_id,)).fetchall())
            flagged_ids = [r["control_id"] for r in linked]
            for cid in flagged_ids:
                conn.execute("UPDATE controls SET status = 'review_required', updated_at = ? WHERE id = ?", (now, cid))
            append_audit_log(
                conn, persona["name"], persona["role"], "OBLIGATION_AMENDED",
                "obligation", obl_id, {"version": obl["version"]}, {"version": new_ver, "flagged_controls": flagged_ids, "summary": summary},
            )
            conn.commit()
            self._send_json({"obligation_id": obl_id, "version": new_ver, "flagged_controls": flagged_ids})
            return

        # M01: Bulk CSV Import (FR-005)
        if path == "/api/obligations/bulk-import":
            require_management_write(persona, conn, "BULK_IMPORT_OBLIGATIONS", "bulk")
            csv_text = str(body.get("csv", "")).strip()
            if not csv_text:
                raise ComplianceError("CSV content is empty")
            reader = csv.DictReader(io.StringIO(csv_text))
            created, rejected = [], []
            now = utc_now_iso()
            valid_types = {"regulatory", "standard", "contractual", "internal"}
            for idx, row in enumerate(reader, start=2):
                title = (row.get("title") or "").strip()
                source = (row.get("source_document") or "").strip()
                clause = (row.get("clause") or "").strip()
                otype = (row.get("obligation_type") or "").strip().lower()
                juris = (row.get("jurisdiction") or "").strip()
                owner = (row.get("owner") or "").strip()
                errs = []
                if not title:
                    errs.append("missing title")
                if not source:
                    errs.append("missing source_document")
                if otype not in valid_types:
                    errs.append(f"invalid obligation_type '{otype}'")
                if not owner:
                    errs.append("missing owner")
                if errs:
                    rejected.append({"row": idx, "reasons": errs})
                    continue
                oid = f"OBL-{uuid.uuid4().hex[:4].upper()}"
                conn.execute(
                    """INSERT INTO obligations (id, title, source_document, clause, obligation_type, jurisdiction,
                       effective_date, applicability_criteria, owner, version, status, summary, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', 'active', ?, ?, ?)""",
                    (oid, title, source, clause or "General", otype, juris or "Global", datetime.now(timezone.utc).strftime("%Y-%m-%d"), "Imported via Bulk CSV", owner, title, now, now),
                )
                created.append(oid)
            append_audit_log(conn, persona["name"], persona["role"], "OBLIGATIONS_BULK_IMPORTED", "obligation", "bulk", None, {"created": len(created), "rejected": len(rejected)})
            conn.commit()
            self._send_json({"created": created, "rejected": rejected})
            return

        # M02: Create Control & Optional Mapping (FR-006, FR-007)
        if path == "/api/controls":
            require_management_write(persona, conn, "CREATE_CONTROL", "new")
            req = ["title", "objective", "nature", "automation_level", "owner", "frequency", "test_procedure", "platform_area"]
            missing = [f for f in req if not str(body.get(f, "")).strip()]
            if missing:
                raise ComplianceError(f"Control cannot be created without mandatory fields (FR-006): {', '.join(missing)}")
            now = utc_now_iso()
            cid = body.get("id") or f"CTL-{body['platform_area']}-{uuid.uuid4().hex[:3].upper()}"
            conn.execute(
                """INSERT INTO controls (id, title, objective, nature, automation_level, owner, frequency,
                   test_procedure, platform_area, status, effectiveness, version, approved_by_owner,
                   created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_approval', 'not_tested', '1.0', ?, ?, ?)""",
                (cid, body["title"].strip(), body["objective"].strip(), body["nature"], body["automation_level"], body["owner"].strip(), body["frequency"].strip(), body["test_procedure"].strip(), body["platform_area"], persona["name"], now, now),
            )
            for oid in body.get("obligation_ids", []):
                conn.execute(
                    "INSERT OR IGNORE INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, 'full', 'Mapped at control design')",
                    (cid, oid),
                )
            append_audit_log(conn, persona["name"], persona["role"], "CONTROL_CREATED", "control", cid, None, {"title": body["title"], "mapped_obligations": body.get("obligation_ids", [])})
            conn.commit()
            self._send_json({"id": cid, "status": "pending_approval"}, 201)
            return

        # M02: Map Control <-> Obligation (FR-007)
        if path == "/api/controls/map":
            require_management_write(persona, conn, "MAP_CONTROL_OBLIGATION", str(body.get("control_id")))
            cid = body.get("control_id")
            oid = body.get("obligation_id")
            cov = body.get("coverage", "full")
            rat = body.get("rationale", "Mapped in Control Library")
            if not cid or not oid:
                raise ComplianceError("control_id and obligation_id are required")
            conn.execute(
                "INSERT OR REPLACE INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, ?, ?)",
                (cid, oid, cov, rat),
            )
            append_audit_log(conn, persona["name"], persona["role"], "CONTROL_OBLIGATION_MAPPED", "control", cid, None, {"obligation_id": oid, "coverage": cov})
            conn.commit()
            self._send_json({"mapped": True, "control_id": cid, "obligation_id": oid})
            return

        # M02: Approve Control Version / Clear Review Required (FR-009)
        if path.startswith("/api/controls/") and path.endswith("/approve"):
            cid = path.split("/")[3]
            require_management_write(persona, conn, "APPROVE_CONTROL", cid)
            ctl = conn.execute("SELECT * FROM controls WHERE id = ?", (cid,)).fetchone()
            if not ctl:
                raise ComplianceError("Control not found", 404)
            if not persona["can_approve_second_line"] and persona["role"] != "executive":
                raise ComplianceError("FR-009 Approval Rule: Control activation/version approval requires 2nd Line Compliance or Executive sign-off.", 403, "ROLE_REQUIRED")
            now = utc_now_iso()
            conn.execute(
                "UPDATE controls SET status = 'active', approved_by_second_line = ?, updated_at = ? WHERE id = ?",
                (persona["name"], now, cid),
            )
            append_audit_log(conn, persona["name"], persona["role"], "CONTROL_APPROVED", "control", cid, {"status": ctl["status"]}, {"status": "active", "approved_by_second_line": persona["name"]})
            conn.commit()
            self._send_json({"control_id": cid, "status": "active", "approved_by": persona["name"]})
            return

        # M05: Run Automated CCM or Manual Control Test (FR-018..020)
        if path.startswith("/api/controls/") and path.endswith("/run-test"):
            cid = path.split("/")[3]
            self._send_json(run_control_test(conn, persona, cid, body))
            return

        # M03/M04: Evaluate or Dry-Run Policy-as-Code (FR-010..016)
        if path == "/api/policies/evaluate":
            policy_id = str(body.get("policy_id", "")).strip()
            if not body.get("dry_run", False):
                require_management_write(persona, conn, "ENFORCE_POLICY", policy_id)
            self._send_json(evaluate_policy(conn, persona, policy_id, body))
            return

        # M04: Controlled Break-Glass Bypass (FR-017)
        if path == "/api/gates/break-glass":
            self._send_json(invoke_break_glass(conn, persona, body))
            return

        # M06: Recompute SP 800-55 Measure (NFR-10, UAT-13)
        if path.startswith("/api/measures/") and path.endswith("/recompute"):
            mid = path.split("/")[3]
            self._send_json(recompute_measure(conn, persona, mid))
            return

        # M07: Verify Evidence SHA-256 Integrity (FR-027)
        if path.startswith("/api/evidence/") and path.endswith("/verify"):
            evd_id = path.split("/")[3]
            self._send_json(verify_evidence_integrity(conn, persona, evd_id))
            return

        # M07: Upload / Record New Evidence (FR-026)
        if path == "/api/evidence":
            require_management_write(persona, conn, "RECORD_EVIDENCE", "new")
            title = str(body.get("title", "")).strip()
            cid = str(body.get("control_id", "")).strip()
            content = str(body.get("payload_content", "")).strip()
            if not title or not cid or not content:
                raise ComplianceError("title, control_id, and payload_content are required (FR-026).")
            now = utc_now_iso()
            evd_id = f"EVD-{uuid.uuid4().hex[:6].upper()}"
            retention = max(180, int(body.get("retention_days", 365)))
            digest = sha256_hex(f"{evd_id}|{cid}|{content}|{persona['name']}|{now}")
            conn.execute(
                """INSERT INTO evidence (id, title, control_id, obligation_ids, period, asset_refs, evidence_type,
                   payload_content, sha256_hash, collector, collected_at, expires_at, retention_days, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'valid')""",
                (
                    evd_id, title, cid, body.get("obligation_ids", "Mapped Obligations"),
                    body.get("period", "2026-Q4"), body.get("asset_refs", "EDP Catalog"),
                    body.get("evidence_type", "Attestation"), content, digest, persona["name"],
                    now, (datetime.now(timezone.utc) + timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ"), retention,
                ),
            )
            append_audit_log(conn, persona["name"], persona["role"], "EVIDENCE_RECORDED", "evidence", evd_id, None, {"control_id": cid, "sha256": digest})
            conn.commit()
            self._send_json({"id": evd_id, "sha256_hash": digest}, 201)
            return

        # M08: Request Exception / Waiver (FR-030)
        if path == "/api/exceptions":
            require_management_write(persona, conn, "REQUEST_EXCEPTION", "new")
            req = ["control_id", "scope", "justification", "compensating_controls", "residual_risk", "expiry_date"]
            missing = [f for f in req if not str(body.get(f, "")).strip()]
            if missing:
                raise ComplianceError(f"Exception cannot be saved without mandatory fields (FR-030): {', '.join(missing)}")
            risk = body["residual_risk"].lower()
            approver_role = "executive" if risk in ("high", "critical") else "compliance"
            now = utc_now_iso()
            ex_id = f"EXC-{uuid.uuid4().hex[:5].upper()}"
            conn.execute(
                """INSERT INTO exceptions (id, control_id, policy_id, scope, justification, compensating_controls,
                   residual_risk, requested_by, required_approver_role, expiry_date, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)""",
                (ex_id, body["control_id"], body.get("policy_id") or None, body["scope"].strip(), body["justification"].strip(), body["compensating_controls"].strip(), risk, persona["name"], approver_role, body["expiry_date"].strip(), now, now),
            )
            append_audit_log(conn, persona["name"], persona["role"], "EXCEPTION_REQUESTED", "exception", ex_id, None, {"residual_risk": risk, "routed_to": approver_role, "expiry": body["expiry_date"]})
            conn.commit()
            self._send_json({"id": ex_id, "required_approver_role": approver_role, "status": "pending"}, 201)
            return

        # M08: Approve / Reject / Revoke Exception with SoD & Delegated Authority Matrix (FR-031, FR-048, UAT-12)
        if path.startswith("/api/exceptions/") and path.endswith("/decision"):
            ex_id = path.split("/")[3]
            require_management_write(persona, conn, "EXCEPTION_DECISION", ex_id)
            ex = conn.execute("SELECT * FROM exceptions WHERE id = ?", (ex_id,)).fetchone()
            if not ex:
                raise ComplianceError("Exception not found", 404)
            decision = str(body.get("decision", "")).lower()
            if decision not in ("approved", "rejected", "revoked"):
                raise ComplianceError("decision must be approved, rejected, or revoked")

            # Enforce Segregation of Duties (FR-048, NFR-19, UAT-12)
            if decision == "approved" and ex["requested_by"].lower() == persona["name"].lower():
                append_audit_log(
                    conn, persona["name"], persona["role"], "SOD_VIOLATION_BLOCKED",
                    "exception", ex_id, None, {"reason": "Control owner / requester attempted to approve own exception (FR-048)"},
                )
                conn.commit()
                raise ComplianceError(
                    f"Segregation of Duties Violation (FR-048 / UAT-12): {persona['name']} requested {ex_id} and cannot approve their own exception. Switch to 2nd Line Compliance or Executive / CDO.",
                    status_code=403,
                    code="SOD_VIOLATION",
                )

            # Enforce Delegated Authority Matrix (FR-031)
            if decision == "approved":
                if ex["required_approver_role"] == "executive" and persona["role"] != "executive":
                    raise ComplianceError(
                        f"Delegated Authority Matrix (FR-031): {ex['residual_risk'].upper()} residual risk exceptions require Executive / CDO approval.",
                        status_code=403,
                        code="AUTHORITY_MATRIX",
                    )
                if ex["required_approver_role"] == "compliance" and persona["role"] not in ("compliance", "executive", "dpo"):
                    raise ComplianceError(
                        "Delegated Authority Matrix (FR-031): Approval requires 2nd Line Compliance, DPO, or Executive authority.",
                        status_code=403,
                        code="AUTHORITY_MATRIX",
                    )

            now = utc_now_iso()
            conn.execute(
                "UPDATE exceptions SET status = ?, approver = ?, updated_at = ? WHERE id = ?",
                (decision, persona["name"], now, ex_id),
            )
            append_audit_log(conn, persona["name"], persona["role"], f"EXCEPTION_{decision.upper()}", "exception", ex_id, {"status": ex["status"]}, {"status": decision, "approver": persona["name"]})
            conn.commit()
            self._send_json({"id": ex_id, "status": decision, "approver": persona["name"]})
            return

        # M09: Create Issue (FR-033)
        if path == "/api/issues":
            require_management_write(persona, conn, "CREATE_ISSUE", "new")
            req = ["title", "severity", "owner", "due_date", "action_plan"]
            missing = [f for f in req if not str(body.get(f, "")).strip()]
            if missing:
                raise ComplianceError(f"Missing mandatory fields (FR-033): {', '.join(missing)}")
            now = utc_now_iso()
            iss_id = f"ISS-{uuid.uuid4().hex[:5].upper()}"
            conn.execute(
                """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
                   action_plan, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?)""",
                (iss_id, body["title"].strip(), body.get("source", f"Logged by {persona['name']}"), body.get("control_id") or None, body.get("platform_area", "A01"), body["severity"], body["owner"].strip(), body["due_date"].strip(), body["action_plan"].strip(), now, now),
            )
            append_audit_log(conn, persona["name"], persona["role"], "ISSUE_CREATED", "issue", iss_id, None, {"title": body["title"], "severity": body["severity"]})
            conn.commit()
            self._send_json({"id": iss_id, "status": "open"}, 201)
            return

        # M09: Verify Retest & Close Issue with Mandatory Retest + SoD (FR-034, FR-048, UAT-09)
        if path.startswith("/api/issues/") and path.endswith("/close"):
            iss_id = path.split("/")[3]
            require_management_write(persona, conn, "CLOSE_ISSUE", iss_id)
            iss = conn.execute("SELECT * FROM issues WHERE id = ?", (iss_id,)).fetchone()
            if not iss:
                raise ComplianceError("Issue not found", 404)
            retest_evd = str(body.get("retest_evidence_id") or iss["retest_evidence_id"] or "").strip()
            retest_passed = bool(body.get("retest_passed", False))
            if not retest_evd or not retest_passed:
                raise ComplianceError(
                    "Mandatory Retest Rule (FR-034 / UAT-09): Issue cannot be closed without linked retest evidence confirming remediation passed.",
                    status_code=400,
                    code="RETEST_REQUIRED",
                )
            if iss["owner"].lower() == persona["name"].lower():
                append_audit_log(conn, persona["name"], persona["role"], "SOD_VIOLATION_BLOCKED", "issue", iss_id, None, {"reason": "Issue owner attempted to self-close without independent review (FR-048)"})
                conn.commit()
                raise ComplianceError(
                    f"Segregation of Duties Violation (FR-048): {persona['name']} owns {iss_id} and cannot independently verify and close their own issue. Switch to 2nd Line Compliance or Executive.",
                    status_code=403,
                    code="SOD_VIOLATION",
                )
            now = utc_now_iso()
            conn.execute(
                "UPDATE issues SET status = 'closed', retest_evidence_id = ?, retest_passed = 1, retested_by = ?, updated_at = ? WHERE id = ?",
                (retest_evd, persona["name"], now, iss_id),
            )
            append_audit_log(conn, persona["name"], persona["role"], "ISSUE_CLOSED_RETESTED", "issue", iss_id, {"status": iss["status"]}, {"status": "closed", "retest_evidence_id": retest_evd, "retested_by": persona["name"]})
            conn.commit()
            self._send_json({"id": iss_id, "status": "closed", "retested_by": persona["name"]})
            return

        # M09: Escalate Overdue Issue (FR-035)
        if path.startswith("/api/issues/") and path.endswith("/escalate"):
            iss_id = path.split("/")[3]
            require_management_write(persona, conn, "ESCALATE_ISSUE", iss_id)
            conn.execute("UPDATE issues SET escalated = 1, updated_at = ? WHERE id = ?", (utc_now_iso(), iss_id))
            append_audit_log(conn, persona["name"], persona["role"], "ISSUE_ESCALATED", "issue", iss_id, None, {"escalated_to": "Executive / CDO"})
            conn.commit()
            self._send_json({"id": iss_id, "escalated": True})
            return

        # M11: Record Data Incident / Personal Data Breach Clock (FR-038, FR-039, UAT-07)
        if path == "/api/incidents":
            require_management_write(persona, conn, "CREATE_INCIDENT", "new")
            title = str(body.get("title", "")).strip()
            asset = str(body.get("affected_assets", "AST-002")).strip()
            if not title:
                raise ComplianceError("Incident title is required (FR-038).")
            is_breach = 1 if body.get("personal_data_breach") else 0
            awareness_dt = datetime.now(timezone.utc)
            awareness = awareness_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            deadline = (awareness_dt + timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%SZ") if is_breach else None
            inc_id = f"INC-{uuid.uuid4().hex[:5].upper()}"
            conn.execute(
                """INSERT INTO incidents (id, title, incident_type, severity, personal_data_breach, awareness_time,
                   authority_deadline, affected_assets, affected_records_est, owner, status, summary)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'investigating', ?)""",
                (
                    inc_id, title, "Personal Data Breach" if is_breach else body.get("incident_type", "Data Incident"),
                    body.get("severity", "high"), is_breach, awareness, deadline, asset,
                    int(body.get("affected_records_est", 500)), body.get("owner", "Dr. Henrik Lind"),
                    body.get("summary", title),
                ),
            )
            append_audit_log(conn, persona["name"], persona["role"], "INCIDENT_RECORDED", "incident", inc_id, None, {"personal_data_breach": bool(is_breach), "gdpr_72h_deadline": deadline})
            conn.commit()
            self._send_json({"id": inc_id, "authority_deadline": deadline}, 201)
            return

        # M11: Record Breach Notification Timestamp (FR-039)
        if path.startswith("/api/incidents/") and path.endswith("/notify"):
            inc_id = path.split("/")[3]
            require_management_write(persona, conn, "BREACH_NOTIFY", inc_id)
            target = body.get("target", "authority")
            now = utc_now_iso()
            if target == "authority":
                conn.execute("UPDATE incidents SET authority_notified_at = ?, status = 'notified' WHERE id = ?", (now, inc_id))
            else:
                conn.execute("UPDATE incidents SET individuals_notified_at = ? WHERE id = ?", (now, inc_id))
            append_audit_log(conn, persona["name"], persona["role"], f"BREACH_{target.upper()}_NOTIFIED", "incident", inc_id, None, {"notified_at": now})
            conn.commit()
            self._send_json({"id": inc_id, "target": target, "notified_at": now})
            return

        # A01: Run Unregistered Asset Discovery Scan (FR-049, UAT-14)
        if path == "/api/assets/discovery-scan":
            require_management_write(persona, conn, "ASSET_DISCOVERY_SCAN", "A01")
            now = utc_now_iso()
            new_id = f"AST-DISC-{uuid.uuid4().hex[:3].upper()}"
            name = f"adhoc_shadow_export_{uuid.uuid4().hex[:4]}"
            conn.execute(
                """INSERT INTO assets (id, urn, name, asset_type, platform_area, domain, owner, steward,
                   classification_tags, purpose_tags, retention_days, days_past_retention, legal_hold,
                   residency, zone, registered, abac_protected, dq_score, ai_context_approved, created_at)
                   VALUES (?, ?, ?, 'Shadow Table', 'A01', 'Unassigned', 'Unassigned', 'Unassigned',
                   'PII (Auto-Detected), Unregistered', 'none', 90, 0, 0, 'EU-West', 'raw', 0, 0, 72.0, 0, ?)""",
                (new_id, f"urn:aiq:edp:table:sandbox.shadow.{name}", name, now),
            )
            iss_id = f"ISS-{uuid.uuid4().hex[:5].upper()}"
            conn.execute(
                """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
                   action_plan, status, created_at, updated_at)
                   VALUES (?, ?, 'A01 Discovery Scan', 'CTL-A01-01', 'A01', 'high', 'Priya Nair', ?, ?, 'open', ?, ?)""",
                (iss_id, f"Unregistered Shadow Table Discovered: {name}", (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%d"), "Register asset in Unity Catalog with owner & ABAC tags, or drop unauthorized shadow table.", now, now),
            )
            append_audit_log(conn, persona["name"], persona["role"], "DISCOVERY_SCAN_EXECUTED", "asset", new_id, None, {"discovered_asset": name, "created_issue_id": iss_id})
            conn.commit()
            self._send_json({"discovered_asset_id": new_id, "asset_name": name, "created_issue_id": iss_id})
            return

        # A07: Retention Deletion or Legal Hold Action (FR-139, UAT-06)
        if path.startswith("/api/assets/") and path.endswith("/retention-action"):
            asset_id = path.split("/")[3]
            require_management_write(persona, conn, "RETENTION_ACTION", asset_id)
            asset = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
            if not asset:
                raise ComplianceError("Asset not found", 404)
            action = str(body.get("action", "purge")).lower()
            now = utc_now_iso()
            evd_id = f"EVD-{uuid.uuid4().hex[:6].upper()}"
            if action == "legal_hold":
                conn.execute("UPDATE assets SET legal_hold = 1 WHERE id = ?", (asset_id,))
                msg = f"Formal Legal Hold placed on {asset['name']} by {persona['name']}."
            else:
                conn.execute("UPDATE assets SET days_past_retention = 0 WHERE id = ?", (asset_id,))
                msg = f"Automated GDPR Art. 5(1)(e) retention purge executed on {asset['name']} ({asset['days_past_retention']}d overdue cleared)."
            payload_str = json.dumps({"asset_id": asset_id, "asset": asset["name"], "action": action, "actor": persona["name"], "timestamp": now}, sort_keys=True)
            digest = sha256_hex(f"{evd_id}|CTL-A07-01|{payload_str}|{persona['name']}|{now}")
            conn.execute(
                """INSERT INTO evidence (id, title, control_id, obligation_ids, period, asset_refs, evidence_type,
                   payload_content, sha256_hash, collector, collected_at, expires_at, retention_days, status)
                   VALUES (?, ?, 'CTL-A07-01', 'OBL-004', '2026-Q4', ?, 'Retention Enforcement Log', ?, ?, ?, ?, ?, 365, 'valid')""",
                (evd_id, msg, asset["name"], payload_str, digest, persona["name"], now, (datetime.now(timezone.utc) + timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")),
            )
            append_audit_log(conn, persona["name"], persona["role"], f"RETENTION_{action.upper()}", "asset", asset_id, None, {"evidence_id": evd_id, "message": msg})
            conn.commit()
            self._send_json({"asset_id": asset_id, "action": action, "evidence_id": evd_id, "message": msg})
            return

        # M13: Record Independent 3rd-Line Auditor Finding (FR-045, NFR-18)
        if path == "/api/assurance/findings":
            if not persona["can_write_auditor_findings"]:
                raise ComplianceError(
                    "Independence Rule (FR-045 / NFR-18): Only Internal Audit (3rd Line) can record independent auditor findings. Switch persona to 'Internal Auditor (3rd Line)'.",
                    status_code=403,
                    code="AUDITOR_ONLY",
                )
            title = str(body.get("title", "")).strip()
            detail = str(body.get("finding_detail", "")).strip()
            if not title or not detail:
                raise ComplianceError("title and finding_detail are required")
            fid = f"AUD-F-{uuid.uuid4().hex[:4].upper()}"
            now = utc_now_iso()
            conn.execute(
                """INSERT INTO auditor_findings (id, engagement, control_id, title, rating, workpaper_ref, finding_detail, auditor, recorded_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (fid, body.get("engagement", "FY26 Q4 Independent EDP Compliance Assurance"), body.get("control_id") or None, title, body.get("rating", "needs_improvement"), body.get("workpaper_ref", f"WP-2026-{uuid.uuid4().hex[:3].upper()}"), detail, f"{persona['name']} (Internal Audit)", now),
            )
            append_audit_log(conn, persona["name"], persona["role"], "AUDITOR_FINDING_RECORDED", "auditor_finding", fid, None, {"title": title, "rating": body.get("rating", "needs_improvement")})
            conn.commit()
            self._send_json({"id": fid, "status": "recorded"}, 201)
            return

        # M14: Update Maturity Tiers & Generate Gap Action Plan (FR-046, UAT-15)
        if path.startswith("/api/maturity/"):
            area_code = path.split("/")[3]
            require_management_write(persona, conn, "UPDATE_MATURITY", area_code)
            row = conn.execute("SELECT * FROM maturity_assessments WHERE area_code = ?", (area_code,)).fetchone()
            if not row:
                raise ComplianceError("Area not found", 404)
            curr = int(body.get("current_tier", row["current_tier"]))
            tgt = int(body.get("target_tier", row["target_tier"]))
            gaps = str(body.get("gaps", row["gaps"])).strip()
            now = utc_now_iso()
            gap_issue_id = row["gap_issue_id"]
            if body.get("generate_gap_plan") and tgt > curr:
                gap_issue_id = f"ISS-GAP-{area_code}-{uuid.uuid4().hex[:3].upper()}"
                conn.execute(
                    """INSERT INTO issues (id, title, source, platform_area, severity, owner, due_date, action_plan, status, created_at, updated_at)
                       VALUES (?, ?, 'M14 Maturity Gap Assessment', ?, 'medium', 'Priya Nair', ?, ?, 'open', ?, ?)""",
                    (gap_issue_id, f"Maturity Gap Closure ({area_code} {row['area_name']}: Tier {curr} -> Tier {tgt})", area_code, (datetime.now(timezone.utc) + timedelta(days=45)).strftime("%Y-%m-%d"), gaps, now, now),
                )
            conn.execute(
                "UPDATE maturity_assessments SET current_tier = ?, target_tier = ?, gaps = ?, assessor = ?, assessed_at = ?, gap_issue_id = ? WHERE area_code = ?",
                (curr, tgt, gaps, persona["name"], datetime.now(timezone.utc).strftime("%Y-%m-%d"), gap_issue_id, area_code),
            )
            append_audit_log(conn, persona["name"], persona["role"], "MATURITY_UPDATED", "maturity", area_code, {"current": row["current_tier"], "target": row["target_tier"]}, {"current": curr, "target": tgt, "gap_issue_id": gap_issue_id})
            conn.commit()
            self._send_json({"area_code": area_code, "current_tier": curr, "target_tier": tgt, "gap_issue_id": gap_issue_id})
            return

        # M12: Generate & Archive Scheduled Board Report (FR-042, RPT-01, UAT-10)
        if path == "/api/reports/board":
            now = utc_now_iso()
            rid = f"BRPT-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
            elems = rows_to_list(conn.execute("SELECT score FROM edp_area_elements").fetchall())
            posture = round(sum(e["score"] for e in elems) / max(1, len(elems)), 1)
            obls = conn.execute("SELECT COUNT(*) AS c FROM obligations").fetchone()["c"]
            eff = conn.execute("SELECT COUNT(*) AS c FROM controls WHERE effectiveness='effective'").fetchone()["c"]
            open_iss = conn.execute("SELECT COUNT(*) AS c FROM issues WHERE status!='closed'").fetchone()["c"]
            waivers = conn.execute("SELECT COUNT(*) AS c FROM exceptions WHERE status='approved'").fetchone()["c"]
            summary = {"obligations": obls, "effective_controls": eff, "open_issues": open_iss, "active_exceptions": waivers, "breach_clocks_on_time": "100%"}
            conn.execute(
                "INSERT INTO board_reports (id, report_code, title, audience, generated_by, generated_at, posture_score, summary_json) VALUES (?, 'RPT-01', ?, 'Board Audit & Risk Committee', ?, ?, ?, ?)",
                (rid, f"Board Compliance & Risk Summary — {datetime.now(timezone.utc).strftime('%d %b %Y')}", persona["name"], now, posture, json.dumps(summary)),
            )
            append_audit_log(conn, persona["name"], persona["role"], "BOARD_REPORT_ARCHIVED", "report", rid, None, {"posture_score": posture})
            conn.commit()
            self._send_json({"id": rid, "posture_score": posture, "summary": summary, "generated_at": now}, 201)
            return

        # UAT-01..UAT-15 Live Verification Suite
        if path == "/api/uat/run":
            results = run_uat_verification_suite(conn)
            passed = len([r for r in results if r["passed"]])
            self._send_json({"passed": passed, "total": len(results), "results": results, "executed_at": utc_now_iso()})
            return

        raise ComplianceError(f"Endpoint {path} not found", 404, "NOT_FOUND")


def run_server(host: str = "127.0.0.1", port: int = 8787) -> None:
    seed_database(force=False)
    httpd = ThreadingHTTPServer((host, port), AssureIQHandler)
    print(f"AssureIQ EDP Compliance Platform running at http://{host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8787"))
    run_server(port=p)
