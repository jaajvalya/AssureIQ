"""M05 Continuous Monitoring & M06 NIST SP 800-55 Measures Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.db.connection import rows_to_list
from app.services.monitoring_service import recompute_measure


def register_monitoring_routes(router: Router) -> None:
    @router.get("/api/monitoring")
    def get_monitoring(ctx: RequestContext) -> JsonResponse:
        tests = rows_to_list(
            ctx.conn.execute(
                """SELECT t.*, c.title AS control_title, c.platform_area
                   FROM control_tests t LEFT JOIN controls c ON c.id = t.control_id
                   ORDER BY t.tested_at DESC"""
            ).fetchall()
        )
        measures = rows_to_list(ctx.conn.execute("SELECT * FROM measures ORDER BY id").fetchall())
        for m in measures:
            m["history"] = rows_to_list(
                ctx.conn.execute(
                    "SELECT period, value, target, status, computed_at FROM measure_values WHERE measure_id = ? ORDER BY id ASC",
                    (m["id"],),
                ).fetchall()
            )
        controls = rows_to_list(ctx.conn.execute("SELECT id, title, platform_area, effectiveness FROM controls ORDER BY id").fetchall())
        return JsonResponse({"control_tests": tests, "measures": measures, "controls": controls})

    @router.post("/api/measures/{id}/recompute")
    def post_recompute_measure(ctx: RequestContext) -> JsonResponse:
        res = recompute_measure(ctx.conn, ctx.persona, ctx.params["id"])
        return JsonResponse(res)
