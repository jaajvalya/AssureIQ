"""Dashboard, Global Search, Personas & Board Report Routes (M12, M15)."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import PERSONAS, require_management_write
from app.services.assurance_service import generate_board_report
from app.services.dashboard_service import build_dashboard_payload, global_search
from app.services.overview_service import build_overview


def register_dashboard_routes(router: Router) -> None:
    @router.get("/api/dashboard")
    def get_dashboard(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(build_dashboard_payload(ctx.conn))

    @router.get("/api/overview")
    def get_overview(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(build_overview(ctx.conn))

    @router.get("/api/personas")
    def get_personas(ctx: RequestContext) -> JsonResponse:
        return JsonResponse({"personas": list(PERSONAS.values())})

    @router.get("/api/search")
    def get_search(ctx: RequestContext) -> JsonResponse:
        return JsonResponse({"results": global_search(ctx.conn, ctx.q("q"))})

    @router.post("/api/reports/board")
    def post_board_report(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "GENERATE_BOARD_REPORT", "RPT-01")
        res = generate_board_report(ctx.conn, ctx.persona)
        return JsonResponse(res, status=201)
