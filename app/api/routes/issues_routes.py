"""M09 Issues, CAPAs, Mandatory Retest Closure & Escalation Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_offset_date, utc_today_str
from app.core.errors import NotFoundError, SegregationOfDutiesError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list


def register_issues_routes(router: Router) -> None:
    @router.get("/api/issues")
    def list_issues(ctx: RequestContext) -> JsonResponse:
        today = utc_today_str()
        issues = rows_to_list(ctx.conn.execute("SELECT * FROM issues ORDER BY created_at DESC").fetchall())
        for iss in issues:
            iss["is_overdue"] = bool(iss["status"] != "closed" and iss["due_date"] and iss["due_date"] < today)
        evidence = rows_to_list(ctx.conn.execute("SELECT id, title, control_id, status FROM evidence ORDER BY collected_at DESC").fetchall())
        controls = rows_to_list(ctx.conn.execute("SELECT id, title, platform_area FROM controls ORDER BY id").fetchall())
        return JsonResponse({"issues": issues, "evidence": evidence, "controls": controls})

    @router.post("/api/issues")
    def create_issue(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_ISSUE", "ISS-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Issue title is required")

        iss_id = new_id("ISS")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date,
               action_plan, retest_evidence_id, retest_passed, retested_by, escalated, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, NULL, 0, 'open', ?, ?)""",
            (
                iss_id,
                title,
                b.get("source") or f"Logged by {ctx.persona['name']}",
                b.get("control_id") or "CTL-A04-01",
                b.get("platform_area") or "A04",
                (b.get("severity") or "high").lower(),
                b.get("owner") or "Priya Nair",
                b.get("due_date") or utc_offset_date(14),
                b.get("action_plan") or "Investigate root cause and execute verified remediation.",
                now,
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ISSUE_CREATED", "issue", iss_id,
            None, {"title": title, "severity": b.get("severity") or "high"},
        )
        ctx.conn.commit()
        iss = row_to_dict(ctx.conn.execute("SELECT * FROM issues WHERE id = ?", (iss_id,)).fetchone())
        return JsonResponse({"id": iss_id, "issue": iss}, status=201)

    @router.post("/api/issues/{id}/close")
    def close_issue(ctx: RequestContext) -> JsonResponse:
        iss_id = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "CLOSE_ISSUE", iss_id)
        b = ctx.body
        iss = row_to_dict(ctx.conn.execute("SELECT * FROM issues WHERE id = ?", (iss_id,)).fetchone())
        if not iss:
            raise NotFoundError(f"Issue '{iss_id}' not found")

        retest_passed = bool(b.get("retest_passed", False))
        ev_id = (b.get("retest_evidence_id") or "").strip()
        if not retest_passed or not ev_id:
            raise ValidationError(
                "Closure blocked (FR-034 / UAT-09): A passed retest and linked WORM evidence record "
                "are mandatory before closing a compliance issue."
            )
        if iss["owner"] == ctx.persona["name"]:
            raise SegregationOfDutiesError(
                "Segregation of Duties (FR-034 / FR-048): Issue owner cannot verify and close their own remediation. "
                "Switch to 2nd Line Compliance or Executive."
            )

        ctx.conn.execute(
            """UPDATE issues SET status = 'closed', retest_evidence_id = ?, retest_passed = 1,
               retested_by = ?, updated_at = ? WHERE id = ?""",
            (ev_id, ctx.persona["name"], utc_now_iso(), iss_id),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ISSUE_CLOSED_WITH_RETEST", "issue", iss_id,
            {"status": iss["status"]}, {"status": "closed", "retest_evidence_id": ev_id},
        )
        ctx.conn.commit()
        return JsonResponse({
            "issue_id": iss_id,
            "status": "closed",
            "retest_evidence_id": ev_id,
            "retested_by": ctx.persona["name"],
        })

    @router.post("/api/issues/{id}/escalate")
    def escalate_issue(ctx: RequestContext) -> JsonResponse:
        iss_id = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "ESCALATE_ISSUE", iss_id)
        iss = row_to_dict(ctx.conn.execute("SELECT * FROM issues WHERE id = ?", (iss_id,)).fetchone())
        if not iss:
            raise NotFoundError(f"Issue '{iss_id}' not found")

        ctx.conn.execute("UPDATE issues SET escalated = 1, updated_at = ? WHERE id = ?", (utc_now_iso(), iss_id))
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ISSUE_ESCALATED", "issue", iss_id,
            {"escalated": 0}, {"escalated": 1, "escalated_by": ctx.persona["name"]},
        )
        ctx.conn.commit()
        return JsonResponse({"issue_id": iss_id, "escalated": True})
