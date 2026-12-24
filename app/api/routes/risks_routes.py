"""M10 Risk Register Routes."""

from __future__ import annotations

from typing import Any, Callable

from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import require_management_write
from app.db.connection import rows_to_list
from app.services import risk_service


def register_risks_routes(router: Router) -> None:
    @router.get("/api/risks")
    def list_risks(ctx: RequestContext) -> JsonResponse:
        owners = ctx.conn.execute("SELECT full_name FROM admin_users WHERE status = 'active' ORDER BY full_name").fetchall()
        return JsonResponse({
            "risks": risk_service.list_risks(ctx.conn),
            "controls": rows_to_list(ctx.conn.execute("SELECT id, title FROM controls ORDER BY id").fetchall()),
            "owners": [r["full_name"] for r in owners],
            "default_appetite": risk_service.default_appetite(ctx.conn),
        })

    @router.get("/api/risks/{id}/history")
    def get_history(ctx: RequestContext) -> JsonResponse:
        return JsonResponse({"history": risk_service.risk_history(ctx.conn, ctx.params["id"])})

    @router.post("/api/risks")
    def create_risk(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_RISK", "RSK-NEW")
        return JsonResponse({"id": risk_service.create_risk(ctx.conn, ctx.persona, ctx.body)}, status=201)

    def add_change(name: str, change: Callable[..., None]) -> None:
        @router.post(f"/api/risks/{{id}}/{name}")
        def handler(ctx: RequestContext) -> dict[str, Any]:
            risk_id = ctx.params["id"]
            require_management_write(ctx.persona, ctx.conn, f"{name.upper()}_RISK", risk_id)
            change(ctx.conn, ctx.persona, risk_id, ctx.body)
            return {"id": risk_id}

    add_change("update", risk_service.update_risk)
    add_change("review", risk_service.review_risk)
    add_change("close", risk_service.close_risk)
    add_change("reopen", risk_service.reopen_risk)
