"""M10 Risk Register / KRIs & M11 Incident Management / 72-Hour GDPR Breach Clock Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_offset_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list


def register_risks_routes(router: Router) -> None:
    @router.get("/api/risks-incidents")
    def list_risks_and_incidents(ctx: RequestContext) -> JsonResponse:
        risks = rows_to_list(ctx.conn.execute("SELECT * FROM risks_kris ORDER BY residual_score DESC").fetchall())
        incidents = rows_to_list(ctx.conn.execute("SELECT * FROM incidents ORDER BY awareness_time DESC").fetchall())
        assets = rows_to_list(ctx.conn.execute("SELECT id, name, domain, residency FROM assets ORDER BY id").fetchall())
        return JsonResponse({"risks": risks, "incidents": incidents, "assets": assets})

    @router.post("/api/incidents")
    def create_incident(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_INCIDENT", "INC-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Incident title is required")

        inc_id = new_id("INC")
        awareness = utc_now_iso()
        is_breach = 1 if b.get("personal_data_breach") else 0
        deadline = utc_offset_iso(hours=72) if is_breach else None

        ctx.conn.execute(
            """INSERT INTO incidents (id, title, incident_type, severity, personal_data_breach, awareness_time,
               authority_deadline, authority_notified_at, individuals_notified_at, affected_assets,
               affected_records_est, owner, status, summary)
               VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, 'investigating', ?)""",
            (
                inc_id,
                title,
                "Personal Data Breach" if is_breach else (b.get("incident_type") or "Data Compliance Incident"),
                (b.get("severity") or "high").lower(),
                is_breach,
                awareness,
                deadline,
                b.get("affected_assets") or "AST-002",
                int(b.get("affected_records_est") or 0),
                "Dr. Henrik Lind" if is_breach else ctx.persona["name"],
                b.get("summary") or title,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"],
            "BREACH_CLOCK_STARTED" if is_breach else "INCIDENT_LOGGED",
            "incident", inc_id, None,
            {"personal_data_breach": bool(is_breach), "authority_deadline": deadline},
        )
        ctx.conn.commit()
        inc = row_to_dict(ctx.conn.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,)).fetchone())
        return JsonResponse({"id": inc_id, "authority_deadline": deadline, "incident": inc}, status=201)

    @router.post("/api/incidents/{id}/notify")
    def notify_incident(ctx: RequestContext) -> JsonResponse:
        inc_id = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "NOTIFY_BREACH", inc_id)
        b = ctx.body
        inc = row_to_dict(ctx.conn.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,)).fetchone())
        if not inc:
            raise NotFoundError(f"Incident '{inc_id}' not found")

        now = utc_now_iso()
        target = b.get("target") or "authority"
        if target == "individuals":
            ctx.conn.execute("UPDATE incidents SET individuals_notified_at = ? WHERE id = ?", (now, inc_id))
        else:
            ctx.conn.execute("UPDATE incidents SET authority_notified_at = ?, status = 'notified' WHERE id = ?", (now, inc_id))

        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "BREACH_NOTIFICATION_RECORDED",
            "incident", inc_id, None, {"target": target, "notified_at": now},
        )
        ctx.conn.commit()
        inc = row_to_dict(ctx.conn.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,)).fetchone())
        return JsonResponse({"notified_at": now, "incident": inc})
