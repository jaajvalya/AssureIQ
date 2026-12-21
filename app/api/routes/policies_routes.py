"""M03 Policy-as-Code & M04 Enforcement Gates Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import require_management_write
from app.db.connection import rows_to_list
from app.services.policy_service import evaluate_policy, invoke_break_glass


def register_policies_routes(router: Router) -> None:
    @router.get("/api/policies")
    def list_policies(ctx: RequestContext) -> JsonResponse:
        policies = rows_to_list(ctx.conn.execute("SELECT * FROM policies ORDER BY id").fetchall())
        decisions = rows_to_list(ctx.conn.execute("SELECT * FROM gate_decisions ORDER BY timestamp DESC LIMIT 50").fetchall())
        assets = rows_to_list(
            ctx.conn.execute("SELECT id, name, classification_tags, purpose_tags, residency, ai_context_approved FROM assets ORDER BY id").fetchall()
        )
        return JsonResponse({"policies": policies, "gate_decisions": decisions, "assets": assets})

    @router.post("/api/policies/evaluate")
    def post_evaluate_policy(ctx: RequestContext) -> JsonResponse:
        b = ctx.body
        policy_id = str(b.get("policy_id") or "POL-001")
        if not bool(b.get("dry_run", False)):
            require_management_write(ctx.persona, ctx.conn, "EVALUATE_POLICY_GATE", policy_id)
        res = evaluate_policy(ctx.conn, ctx.persona, policy_id, b)
        return JsonResponse(res, status=201)

    @router.post("/api/gates/break-glass")
    def post_break_glass(ctx: RequestContext) -> JsonResponse:
        res = invoke_break_glass(ctx.conn, ctx.persona, ctx.body)
        return JsonResponse(res, status=201)
