"""EDP Areas A01-A10 (45 Elements), Assets, Discovery Scan, Lineage Impact & Retention Routes."""

from __future__ import annotations

import json

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_offset_date
from app.core.errors import NotFoundError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.evidence_service import create_evidence_record
from app.services.lineage_service import traverse_lineage_impact


def register_edp_areas_routes(router: Router) -> None:
    @router.get("/api/edp-areas")
    def list_edp_areas(ctx: RequestContext) -> JsonResponse:
        elements = rows_to_list(ctx.conn.execute("SELECT * FROM edp_area_elements ORDER BY area_code, id").fetchall())
        grouped: dict[str, dict] = {}
        for el in elements:
            code = el["area_code"]
            if code not in grouped:
                grouped[code] = {"area_code": code, "area_name": el["area_name"], "elements": [], "scores": []}
            grouped[code]["elements"].append(el)
            grouped[code]["scores"].append(el["score"])
        areas = []
        for code in sorted(grouped.keys()):
            g = grouped[code]
            g["avg_score"] = round(sum(g["scores"]) / len(g["scores"]), 1)
            g["element_count"] = len(g["elements"])
            del g["scores"]
            areas.append(g)

        assets = rows_to_list(ctx.conn.execute("SELECT * FROM assets ORDER BY id").fetchall())
        ropa = rows_to_list(ctx.conn.execute("SELECT * FROM ropa_activities ORDER BY id").fetchall())
        lineage = rows_to_list(ctx.conn.execute("SELECT * FROM lineage_edges ORDER BY id").fetchall())
        return JsonResponse({
            "elements": elements,
            "areas": areas,
            "assets": assets,
            "ropa": ropa,
            "lineage_edges": lineage,
        })

    @router.post("/api/assets/discovery-scan")
    def run_discovery_scan(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "ASSET_DISCOVERY_SCAN", "A01")
        new_asset_id = new_id("AST")
        now = utc_now_iso()
        asset_name = f"adhoc_partner_dump_{new_asset_id[-4:].lower()}"
        ctx.conn.execute(
            """INSERT INTO assets (id, urn, name, asset_type, platform_area, domain, owner, steward,
               classification_tags, purpose_tags, retention_days, days_past_retention, legal_hold,
               residency, zone, registered, abac_protected, dq_score, ai_context_approved, ropa_id, created_at)
               VALUES (?, ?, ?, 'Delta Table', 'A01', 'Unassigned', 'Unassigned', 'Unassigned',
               'Unclassified, Suspected PII', 'none', 90, 0, 0, 'EU-West', 'raw', 0, 0, 68.0, 0, NULL, ?)""",
            (new_asset_id, f"urn:pramaan:edp:table:sandbox.discovered.{asset_name}", asset_name, now),
        )
        iss_id = new_id("ISS")
        ctx.conn.execute(
            """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
               action_plan, retest_evidence_id, retest_passed, retested_by, escalated, status, created_at, updated_at)
               VALUES (?, ?, 'Discovery Scan (A01)', 'CTL-A01-01', 'A01', 'high', 'Priya Nair', ?,
               'Classify newly discovered asset, assign accountable owner, or quarantine from catalog grants.',
               NULL, 0, NULL, 0, 'open', ?, ?)""",
            (iss_id, f"Unregistered Asset Discovered: {asset_name}", utc_offset_date(5), now, now),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ASSET_DISCOVERY_SCAN", "asset", new_asset_id,
            None, {"asset_name": asset_name, "issue_id": iss_id},
        )
        ctx.conn.commit()
        return JsonResponse(
            {
                "discovered_asset_id": new_asset_id,
                "asset_name": asset_name,
                "issue_id": iss_id,
                "created_issue_id": iss_id,
            },
            status=201,
        )

    @router.get("/api/assets/{id}/impact")
    def get_asset_impact(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(traverse_lineage_impact(ctx.conn, ctx.params["id"]))

    @router.post("/api/assets/{id}/retention-action")
    def post_retention_action(ctx: RequestContext) -> JsonResponse:
        aid = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "RETENTION_ACTION", aid)
        asset = row_to_dict(ctx.conn.execute("SELECT * FROM assets WHERE id = ?", (aid,)).fetchone())
        if not asset:
            raise NotFoundError(f"Asset '{aid}' not found")

        action = (ctx.body.get("action") or "purge").lower()
        if action == "legal_hold":
            ctx.conn.execute("UPDATE assets SET legal_hold = 1 WHERE id = ?", (aid,))
            msg = f"Legal hold applied to '{asset['name']}' (GDPR Art. 5(1)(e) exception documented)."
        else:
            ctx.conn.execute("UPDATE assets SET days_past_retention = 0 WHERE id = ?", (aid,))
            msg = f"Retention purge executed on '{asset['name']}' (0 days past retention)."

        evd_id, _ = create_evidence_record(
            ctx.conn,
            title=f"Retention {action.replace('_', ' ').title()}: {asset['name']}",
            control_id="CTL-A07-01",
            obligation_ids="OBL-004",
            period="2026-Q4",
            asset_refs=aid,
            evidence_type="Retention Action Log",
            payload_content=json.dumps({"asset_id": aid, "asset_name": asset["name"], "action": action, "actor": ctx.persona["name"]}, sort_keys=True),
            collector=ctx.persona["name"],
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], f"RETENTION_{action.upper()}", "asset", aid,
            {"days_past_retention": asset["days_past_retention"], "legal_hold": asset["legal_hold"]},
            {"action": action, "evidence_id": evd_id},
        )
        ctx.conn.commit()
        return JsonResponse({"asset_id": aid, "action": action, "status": "completed", "message": msg, "evidence_id": evd_id})
