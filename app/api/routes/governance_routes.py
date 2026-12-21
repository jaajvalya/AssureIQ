"""M15 Governance, Hash-Chained Audit Trail, Integrations, RACI, UAT Suite & OpenAPI Routes."""

from __future__ import annotations

from app.api.openapi import build_openapi_spec
from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import utc_now_iso
from app.core.rbac import PERSONAS
from app.db.audit_log import verify_audit_chain
from app.db.connection import rows_to_list
from app.services.uat_service import run_uat_verification_suite

RACI_MATRIX = [
    {"activity": "Obligation register & mapping (M01–M02)", "first_line": "C", "second_line": "R / A", "third_line": "I", "exec": "I"},
    {"activity": "Control design & ownership (M02)", "first_line": "R / A", "second_line": "C", "third_line": "I", "exec": "I"},
    {"activity": "Policy-as-code authoring & gates (M03–M04)", "first_line": "R", "second_line": "A", "third_line": "I", "exec": "I"},
    {"activity": "Continuous monitoring & measures (M05–M06)", "first_line": "R", "second_line": "A", "third_line": "I", "exec": "I"},
    {"activity": "Evidence collection & retention (M07)", "first_line": "R", "second_line": "A", "third_line": "I", "exec": "I"},
    {"activity": "Exceptions & waivers — Low/Med (M08)", "first_line": "R (Req)", "second_line": "A", "third_line": "I", "exec": "I"},
    {"activity": "Exceptions & waivers — High/Crit (M08)", "first_line": "R (Req)", "second_line": "C", "third_line": "I", "exec": "A"},
    {"activity": "Issues & remediation closure (M09)", "first_line": "R (Fix)", "second_line": "A (Retest)", "third_line": "I", "exec": "I"},
    {"activity": "Personal-data breach notification <=72h (M11)", "first_line": "R", "second_line": "A (DPO)", "third_line": "I", "exec": "I"},
    {"activity": "Independent assurance & audit pack (M13)", "first_line": "C", "second_line": "C", "third_line": "R / A", "exec": "I"},
    {"activity": "Board posture & maturity approval (M12, M14)", "first_line": "C", "second_line": "R", "third_line": "C", "exec": "A"},
]


def _format_uat_payload(results: list[dict]) -> dict:
    passed = sum(1 for r in results if r["passed"])
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
        "verified_at": utc_now_iso(),
    }


def register_governance_routes(router: Router) -> None:
    @router.get("/api/governance")
    def get_governance(ctx: RequestContext) -> JsonResponse:
        audit_logs = rows_to_list(ctx.conn.execute("SELECT * FROM audit_log ORDER BY seq DESC LIMIT 100").fetchall())
        chain_status = verify_audit_chain(ctx.conn)
        integrations = rows_to_list(ctx.conn.execute("SELECT * FROM integrations ORDER BY id").fetchall())
        uat = _format_uat_payload(run_uat_verification_suite(ctx.conn))
        return JsonResponse({
            "audit_log": audit_logs,
            "chain_status": chain_status,
            "integrations": integrations,
            "personas": list(PERSONAS.values()),
            "raci": RACI_MATRIX,
            "uat": uat,
        })

    @router.post("/api/uat/run")
    def post_run_uat(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(_format_uat_payload(run_uat_verification_suite(ctx.conn)))

    @router.get("/api/openapi.json")
    def get_openapi(ctx: RequestContext) -> JsonResponse:
        return JsonResponse(build_openapi_spec())
