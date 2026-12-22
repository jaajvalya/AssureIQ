"""M08 Policy Exceptions & Waivers Routes (SoD + Delegated Authority Matrix)."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_offset_date
from app.core.errors import (
    AuthorityMatrixError,
    NotFoundError,
    SegregationOfDutiesError,
    ValidationError,
)
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.policy_service import expire_stale_waivers


def register_exceptions_routes(router: Router) -> None:
    @router.get("/api/exceptions")
    def list_exceptions(ctx: RequestContext) -> JsonResponse:
        expired_count = expire_stale_waivers(ctx.conn)
        if expired_count:
            ctx.conn.commit()
        exceptions = rows_to_list(ctx.conn.execute("SELECT * FROM exceptions ORDER BY created_at DESC").fetchall())
        controls = rows_to_list(ctx.conn.execute("SELECT id, title FROM controls ORDER BY id").fetchall())
        policies = rows_to_list(ctx.conn.execute("SELECT id, name, control_id FROM policies ORDER BY id").fetchall())
        return JsonResponse({
            "exceptions": exceptions,
            "auto_expired_count": expired_count,
            "controls": controls,
            "policies": policies,
        })

    @router.post("/api/exceptions")
    def request_exception(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "REQUEST_EXCEPTION", "EXC-NEW")
        b = ctx.body
        scope = (b.get("scope") or "").strip()
        justification = (b.get("justification") or "").strip()
        compensating = (b.get("compensating_controls") or "").strip()
        if not scope or not justification or not compensating:
            raise ValidationError("Scope, justification, and compensating controls are all required (FR-030)")

        residual = (b.get("residual_risk") or "medium").lower()
        required_role = "executive" if residual in ("high", "critical") else "compliance"
        ex_id = new_id("EXC")
        now = utc_now_iso()
        expiry = b.get("expiry_date") or utc_offset_date(30)

        ctx.conn.execute(
            """INSERT INTO exceptions (id, control_id, policy_id, scope, justification, compensating_controls,
               residual_risk, requested_by, required_approver_role, approver, expiry_date, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, 'pending', ?, ?)""",
            (
                ex_id,
                b.get("control_id") or "CTL-A03-02",
                b.get("policy_id") or "POL-002",
                scope,
                justification,
                compensating,
                residual,
                ctx.persona["name"],
                required_role,
                expiry,
                now,
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EXCEPTION_REQUESTED", "exception", ex_id,
            None, {"scope": scope, "residual_risk": residual, "expiry": expiry},
        )
        ctx.conn.commit()
        ex = row_to_dict(ctx.conn.execute("SELECT * FROM exceptions WHERE id = ?", (ex_id,)).fetchone())
        return JsonResponse({"id": ex_id, "required_approver_role": required_role, "exception": ex}, status=201)

    @router.post("/api/exceptions/{id}/decision")
    def decide_exception(ctx: RequestContext) -> JsonResponse:
        ex_id = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "DECIDE_EXCEPTION", ex_id)
        b = ctx.body
        ex = row_to_dict(ctx.conn.execute("SELECT * FROM exceptions WHERE id = ?", (ex_id,)).fetchone())
        if not ex:
            raise NotFoundError(f"Exception '{ex_id}' not found")

        decision = (b.get("decision") or "approved").lower()
        if decision not in ("approved", "rejected", "revoked"):
            raise ValidationError("decision must be approved, rejected, or revoked")

        if decision == "approved":
            if ex["requested_by"] == ctx.persona["name"]:
                raise SegregationOfDutiesError(
                    "Segregation of Duties (FR-031 / FR-048): The requestor cannot approve their own exception. "
                    "Switch persona to 2nd Line Compliance or Executive."
                )
            if ex["residual_risk"] in ("high", "critical") and not ctx.persona["can_approve_high_risk_exception"]:
                raise AuthorityMatrixError(
                    f"Delegated Authority Matrix (FR-031): {ex['residual_risk'].upper()} residual-risk exceptions "
                    "require Executive / CDO approval. Switch persona to Executive."
                )

        ctx.conn.execute(
            "UPDATE exceptions SET status = ?, approver = ?, updated_at = ? WHERE id = ?",
            (decision, ctx.persona["name"], utc_now_iso(), ex_id),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], f"EXCEPTION_{decision.upper()}",
            "exception", ex_id, {"status": ex["status"]}, {"status": decision, "approver": ctx.persona["name"]},
        )
        ctx.conn.commit()
        return JsonResponse({"exception_id": ex_id, "status": decision, "approver": ctx.persona["name"]})
