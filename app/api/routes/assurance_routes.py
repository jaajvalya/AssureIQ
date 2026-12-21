"""M13 Internal Audit Assurance Workspace, Audit Pack Export & M14 CSF 2.0 Maturity Routes."""

from __future__ import annotations

from app.api.router import BinaryResponse, JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_offset_date, utc_today_str
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_auditor_role, require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.assurance_service import build_audit_pack_dict, build_audit_pack_zip


def register_assurance_routes(router: Router) -> None:
    @router.get("/api/assurance")
    def get_assurance(ctx: RequestContext) -> JsonResponse:
        findings = rows_to_list(ctx.conn.execute("SELECT * FROM auditor_findings ORDER BY recorded_at DESC").fetchall())
        maturity = rows_to_list(ctx.conn.execute("SELECT * FROM maturity_assessments ORDER BY area_code").fetchall())
        controls = rows_to_list(ctx.conn.execute("SELECT id, title, platform_area, effectiveness FROM controls ORDER BY id").fetchall())
        return JsonResponse({
            "auditor_findings": findings,
            "findings": findings,
            "maturity": maturity,
            "controls": controls,
        })

    @router.post("/api/assurance/findings")
    def create_auditor_finding(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Finding title is required")

        fid = new_id("AUD-F")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO auditor_findings (id, engagement, control_id, title, rating, workpaper_ref,
               finding_detail, auditor, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                fid,
                b.get("engagement") or "FY26 Q4 Independent EDP Compliance Assurance",
                b.get("control_id") or "CTL-A07-01",
                title,
                b.get("rating") or "needs_improvement",
                b.get("workpaper_ref") or f"WP-2026-{fid[-4:]}",
                b.get("finding_detail") or title,
                ctx.persona["name"],
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "AUDITOR_FINDING_RECORDED",
            "auditor_finding", fid, None, {"control_id": b.get("control_id"), "rating": b.get("rating")},
        )
        ctx.conn.commit()
        finding = row_to_dict(ctx.conn.execute("SELECT * FROM auditor_findings WHERE id = ?", (fid,)).fetchone())
        return JsonResponse({"id": fid, "finding": finding}, status=201)

    @router.get("/api/assurance/audit-pack")
    def export_audit_pack(ctx: RequestContext) -> JsonResponse | BinaryResponse:
        period = ctx.q("period", "2026-Q4")
        scope = ctx.q("scope", "Enterprise Data Platform (A01-A10)")
        fmt = ctx.q("format", "json").lower()
        if fmt == "zip":
            zip_bytes = build_audit_pack_zip(ctx.conn, scope=scope, period=period)
            return BinaryResponse(
                payload=zip_bytes,
                content_type="application/zip",
                filename=f"AssureIQ_Audit_Pack_{period}.zip",
            )
        return JsonResponse(build_audit_pack_dict(ctx.conn, scope=scope, period=period))

    @router.post("/api/maturity/{area_code}")
    def update_maturity(ctx: RequestContext) -> JsonResponse:
        area_code = ctx.params["area_code"]
        require_management_write(ctx.persona, ctx.conn, "UPDATE_MATURITY", area_code)
        b = ctx.body
        row = row_to_dict(ctx.conn.execute("SELECT * FROM maturity_assessments WHERE area_code = ?", (area_code,)).fetchone())
        if not row:
            raise NotFoundError(f"Maturity area '{area_code}' not found")

        new_tier = max(1, min(4, int(b.get("current_tier") or row["current_tier"])))
        target_tier = max(1, min(4, int(b.get("target_tier") or row["target_tier"])))
        gaps = b.get("gaps") if b.get("gaps") is not None else row["gaps"]
        gap_issue_id = row["gap_issue_id"]
        now = utc_now_iso()

        if new_tier < target_tier and bool(b.get("create_gap_issue", False)):
            gap_issue_id = new_id("ISS")
            ctx.conn.execute(
                """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
                   action_plan, retest_evidence_id, retest_passed, retested_by, escalated, status, created_at, updated_at)
                   VALUES (?, ?, 'CSF 2.0 Maturity Gap (M14)', NULL, ?, 'medium', 'Marcus Chen', ?, ?, NULL, 0, NULL, 0, 'open', ?, ?)""",
                (
                    gap_issue_id,
                    f"Maturity Gap Action ({area_code}): Advance Tier {new_tier} -> Tier {target_tier}",
                    area_code,
                    utc_offset_date(45),
                    gaps or f"Execute roadmap to reach NIST CSF 2.0 Tier {target_tier} for {row['area_name']}.",
                    now,
                    now,
                ),
            )

        ctx.conn.execute(
            """UPDATE maturity_assessments SET current_tier = ?, target_tier = ?, gaps = ?,
               gap_issue_id = ?, assessor = ?, assessed_at = ? WHERE area_code = ?""",
            (new_tier, target_tier, gaps, gap_issue_id, ctx.persona["name"], utc_today_str(), area_code),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "MATURITY_UPDATED", "maturity", area_code,
            {"current_tier": row["current_tier"]},
            {"current_tier": new_tier, "target_tier": target_tier, "gap_issue_id": gap_issue_id},
        )
        ctx.conn.commit()
        updated = row_to_dict(ctx.conn.execute("SELECT * FROM maturity_assessments WHERE area_code = ?", (area_code,)).fetchone())
        return JsonResponse({
            "current_tier": new_tier,
            "target_tier": target_tier,
            "gap_issue_id": gap_issue_id,
            "maturity": updated,
        })
