"""M02 Control Framework, Mappings, Dual-Line Approval & Test Execution Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.monitoring_service import run_control_test


def register_controls_routes(router: Router) -> None:
    @router.get("/api/controls")
    def list_controls(ctx: RequestContext) -> JsonResponse:
        controls = rows_to_list(ctx.conn.execute("SELECT * FROM controls ORDER BY id").fetchall())
        for ctl in controls:
            mapped_obls = rows_to_list(
                ctx.conn.execute(
                    """SELECT o.id, o.id AS obligation_id, o.title, o.title AS obligation_title,
                              o.obligation_type, o.status, m.coverage
                       FROM control_obligation_map m JOIN obligations o ON o.id = m.obligation_id
                       WHERE m.control_id = ?""",
                    (ctl["id"],),
                ).fetchall()
            )
            ctl["obligations"] = mapped_obls
            ctl["mapped_obligations"] = mapped_obls
            ctl["evidence_count"] = ctx.conn.execute(
                "SELECT COUNT(*) AS c FROM evidence WHERE control_id = ?", (ctl["id"],)
            ).fetchone()["c"]
            ctl["framework_refs"] = rows_to_list(
                ctx.conn.execute("SELECT * FROM framework_refs WHERE control_id = ?", (ctl["id"],)).fetchall()
            )
            ctl["policies"] = rows_to_list(
                ctx.conn.execute(
                    "SELECT id, name, rule_language, status, severity FROM policies WHERE control_id = ?",
                    (ctl["id"],),
                ).fetchall()
            )
        unmapped_obligations = rows_to_list(
            ctx.conn.execute(
                """SELECT o.id, o.title, o.source_document, o.clause, o.obligation_type, o.owner
                   FROM obligations o
                   LEFT JOIN control_obligation_map m ON o.id = m.obligation_id
                   WHERE m.obligation_id IS NULL"""
            ).fetchall()
        )
        orphan_controls = [
            r["id"]
            for r in ctx.conn.execute(
                """SELECT c.id
                   FROM controls c
                   LEFT JOIN control_obligation_map m ON c.id = m.control_id
                   WHERE m.control_id IS NULL"""
            ).fetchall()
        ]
        all_obligations = rows_to_list(ctx.conn.execute("SELECT id, title, obligation_type FROM obligations ORDER BY id").fetchall())
        return JsonResponse({
            "controls": controls,
            "unmapped_obligations": unmapped_obligations,
            "orphan_controls": orphan_controls,
            "all_obligations": all_obligations,
        })

    @router.post("/api/controls")
    def create_control(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_CONTROL", "CTL-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Control title is required")

        cid = b.get("id") or new_id("CTL")
        category = (b.get("control_category") or "compliance").strip()
        if category not in {"governance", "compliance"}:
            raise ValidationError("control_category must be 'governance' or 'compliance'")
        gov_pillar = (b.get("governance_pillar") or "").strip() if category == "governance" else ""
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO controls (id, title, objective, nature, automation_level, owner, frequency,
               test_procedure, platform_area, control_category, governance_pillar, status, effectiveness,
               version, approved_by_owner, approved_by_second_line, last_tested_at, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_approval', 'not_tested', '1.0', ?, NULL, NULL, ?, ?)""",
            (
                cid,
                title,
                b.get("objective") or title,
                b.get("nature") or "preventive",
                b.get("automation_level") or "automated",
                b.get("owner") or ctx.persona["name"],
                b.get("frequency") or "Continuous",
                b.get("test_procedure") or "Automated control check with evidence logging",
                b.get("platform_area") or "A01",
                category,
                gov_pillar,
                ctx.persona["name"] if ctx.persona["role"] == "owner" else None,
                now,
                now,
            ),
        )
        obl_ids = list(b.get("obligation_ids") or [])
        if b.get("obligation_id"):
            obl_ids.append(b["obligation_id"])
        for ob_id in obl_ids:
            ctx.conn.execute(
                "INSERT OR IGNORE INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, 'full', 'Initial mapping')",
                (cid, ob_id),
            )
        append_audit_log(ctx.conn, ctx.persona["name"], ctx.persona["role"], "CONTROL_CREATED", "control", cid, None, {"title": title})
        ctx.conn.commit()
        ctl = row_to_dict(ctx.conn.execute("SELECT * FROM controls WHERE id = ?", (cid,)).fetchone())
        return JsonResponse({"id": cid, "control": ctl}, status=201)

    @router.post("/api/controls/map")
    def map_control_obligation(ctx: RequestContext) -> JsonResponse:
        b = ctx.body
        cid = b.get("control_id")
        oid = b.get("obligation_id")
        require_management_write(ctx.persona, ctx.conn, "MAP_CONTROL_OBLIGATION", str(cid or "MAP"))
        if not cid or not oid:
            raise ValidationError("control_id and obligation_id are required")
        ctx.conn.execute(
            """INSERT INTO control_obligation_map (control_id, obligation_id, coverage, rationale) VALUES (?, ?, ?, ?)
               ON CONFLICT(control_id, obligation_id) DO UPDATE SET coverage = excluded.coverage, rationale = excluded.rationale""",
            (cid, oid, b.get("coverage") or "full", b.get("rationale") or "Mapped via Control Library"),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "CONTROL_OBLIGATION_MAPPED",
            "control", cid, None, {"obligation_id": oid},
        )
        ctx.conn.commit()
        return JsonResponse({"mapped": True, "control_id": cid, "obligation_id": oid})

    @router.post("/api/controls/{id}/approve")
    def approve_control(ctx: RequestContext) -> JsonResponse:
        cid = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "APPROVE_CONTROL", cid)
        ctl = row_to_dict(ctx.conn.execute("SELECT * FROM controls WHERE id = ?", (cid,)).fetchone())
        if not ctl:
            raise NotFoundError(f"Control '{cid}' not found")

        owner_app = ctl["approved_by_owner"]
        sec_app = ctl["approved_by_second_line"]
        if ctx.persona["role"] == "owner":
            owner_app = ctx.persona["name"]
        else:
            sec_app = ctx.persona["name"]
            if not owner_app:
                owner_app = ctl["owner"]

        new_status = "active" if (owner_app and sec_app) else "pending_approval"
        ctx.conn.execute(
            "UPDATE controls SET approved_by_owner = ?, approved_by_second_line = ?, status = ?, updated_at = ? WHERE id = ?",
            (owner_app, sec_app, new_status, utc_now_iso(), cid),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "CONTROL_APPROVED", "control", cid,
            {"status": ctl["status"]}, {"status": new_status, "approved_by_owner": owner_app, "approved_by_second_line": sec_app},
        )
        ctx.conn.commit()
        return JsonResponse({
            "control_id": cid,
            "status": new_status,
            "approved_by": ctx.persona["name"],
            "approved_by_owner": owner_app,
            "approved_by_second_line": sec_app,
        })

    @router.post("/api/controls/{id}/run-test")
    def execute_control_test(ctx: RequestContext) -> JsonResponse:
        cid = ctx.params["id"]
        res = run_control_test(ctx.conn, ctx.persona, cid, ctx.body)
        return JsonResponse(res, status=201)
