"""M15 Governance, Hash-Chained Audit Trail & OpenAPI Routes."""

from __future__ import annotations

from app.api.openapi import build_openapi_spec
from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import PERSONAS
from app.db.audit_log import verify_audit_chain
from app.db.connection import rows_to_list


def register_governance_routes(router: Router) -> None:
    @router.get("/api/governance")
    def get_governance(ctx: RequestContext) -> JsonResponse:
        audit_logs = rows_to_list(ctx.conn.execute("SELECT * FROM audit_log ORDER BY seq DESC LIMIT 100").fetchall())
        chain_status = verify_audit_chain(ctx.conn)
        return JsonResponse({
            "audit_log": audit_logs,
            "chain_status": chain_status,
            "personas": list(PERSONAS.values()),
        })

    @router.get("/api/openapi.json")
    def get_openapi(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(build_openapi_spec())
