"""Audit Routes: process flow, findings, heatmap and reports."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import require_auditor_role, require_management_write
from app.db.connection import rows_to_list
from app.services import audit_report_service, audit_service


def register_audit_routes(router: Router) -> None:
    @router.get("/api/audit")
    def get_audit(ctx: RequestContext) -> JsonResponse:
        return JsonResponse({
            "stages": [dict(zip(("key", "name", "who", "what"), stage)) for stage in audit_service.STAGES],
            "engagements": audit_service.list_engagements(ctx.conn),
            "findings": audit_service.list_findings(ctx.conn),
            "reports": audit_service.list_reports(ctx.conn),
            "controls": rows_to_list(ctx.conn.execute("SELECT id, title, platform_area FROM controls WHERE status != 'retired' ORDER BY id").fetchall()),
            "people": [r["full_name"] for r in ctx.conn.execute("SELECT full_name FROM admin_users WHERE status = 'active' ORDER BY full_name")],
        })

    @router.post("/api/audit/engagements")
    def create_engagement(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        return JsonResponse({"id": audit_service.create_engagement(ctx.conn, ctx.persona, ctx.body)}, status=201)

    @router.post("/api/audit/engagements/{engagement_id}/update")
    def update_engagement(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        audit_service.update_engagement(ctx.conn, ctx.persona, ctx.params["engagement_id"], ctx.body)
        return JsonResponse({"id": ctx.params["engagement_id"]})

    @router.post("/api/audit/engagements/{engagement_id}/advance")
    def advance_engagement(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        return JsonResponse({"stage": audit_service.advance_engagement(ctx.conn, ctx.persona, ctx.params["engagement_id"])})

    @router.post("/api/assurance/findings")
    def create_finding(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        finding = audit_service.create_finding(ctx.conn, ctx.persona, ctx.body)
        return JsonResponse({"id": finding["id"], "finding": finding}, status=201)

    @router.post("/api/assurance/findings/{finding_id}/respond")
    def respond_to_finding(ctx: RequestContext) -> JsonResponse:
        finding_id = ctx.params["finding_id"]
        require_management_write(ctx.persona, ctx.conn, "RESPOND_TO_FINDING", finding_id)
        audit_service.respond_to_finding(ctx.conn, ctx.persona, finding_id, ctx.body)
        return JsonResponse({"id": finding_id})

    @router.post("/api/assurance/findings/{finding_id}/complete")
    def complete_action(ctx: RequestContext) -> JsonResponse:
        finding_id = ctx.params["finding_id"]
        require_management_write(ctx.persona, ctx.conn, "COMPLETE_FINDING_ACTION", finding_id)
        audit_service.complete_action(ctx.conn, ctx.persona, finding_id, ctx.body)
        return JsonResponse({"id": finding_id})

    @router.post("/api/assurance/findings/{finding_id}/check")
    def check_action(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        audit_service.check_action(ctx.conn, ctx.persona, ctx.params["finding_id"], ctx.body)
        return JsonResponse({"id": ctx.params["finding_id"]})

    @router.get("/api/audit/heatmap")
    def get_heatmap(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(audit_service.build_heatmap(ctx.conn))

    @router.get("/api/audit/reports/{kind}")
    def get_draft_report(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(audit_report_service.build_report(ctx.conn, ctx.params["kind"], ctx.q("engagement")))

    @router.post("/api/audit/reports/{kind}")
    def issue_report(ctx: RequestContext) -> JsonResponse:
        require_auditor_role(ctx.persona)
        return JsonResponse({"id": audit_report_service.issue_report(ctx.conn, ctx.persona, ctx.params["kind"], ctx.body)}, status=201)

    @router.get("/api/audit/issued/{report_id}")
    def get_issued_report(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(audit_report_service.read_issued_report(ctx.conn, ctx.params["report_id"]))
