"""M01 Regulatory, Standard, Contractual & Internal Obligations Routes."""

from __future__ import annotations

import csv
import io
import sqlite3

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso, utc_today_str
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_management_write
from app.core.validation import validate_fields
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.db.integrity import to_domain_error


def register_obligations_routes(router: Router) -> None:
    @router.get("/api/obligations")
    def list_obligations(ctx: RequestContext) -> JsonResponse:
        ob_type = ctx.q("type")
        status = ctx.q("status")
        q = ctx.q("q")
        legal_entity = ctx.q("legal_entity")
        domain = ctx.q("domain")
        role = ctx.q("role")

        sql = "SELECT * FROM obligations WHERE 1=1"
        params: list[str] = []
        if ob_type and ob_type != "all":
            sql += " AND obligation_type = ?"
            params.append(ob_type)
        if status and status != "all":
            sql += " AND status = ?"
            params.append(status)
        if q:
            sql += " AND (LOWER(title) LIKE ? OR LOWER(source_document) LIKE ? OR LOWER(id) LIKE ?)"
            like = f"%{q.lower()}%"
            params.extend([like, like, like])
        if legal_entity or domain or role:
            sub = "SELECT DISTINCT obligation_id FROM applicability WHERE 1=1"
            if legal_entity:
                sub += " AND legal_entity = ?"
                params.append(legal_entity)
            if domain:
                sub += " AND domain = ?"
                params.append(domain)
            if role:
                sub += " AND role = ?"
                params.append(role)
            sql += f" AND id IN ({sub})"
        sql += " ORDER BY id"

        obligations = rows_to_list(ctx.conn.execute(sql, params).fetchall())
        for ob in obligations:
            ob["mapped_controls"] = rows_to_list(
                ctx.conn.execute(
                    """SELECT c.id, c.title, c.platform_area, c.status, c.effectiveness, m.coverage
                       FROM control_obligation_map m JOIN controls c ON c.id = m.control_id
                       WHERE m.obligation_id = ?""",
                    (ob["id"],),
                ).fetchall()
            )
            ob["versions"] = rows_to_list(
                ctx.conn.execute(
                    "SELECT * FROM obligation_versions WHERE obligation_id = ? ORDER BY id DESC",
                    (ob["id"],),
                ).fetchall()
            )

        applicability = rows_to_list(ctx.conn.execute("SELECT * FROM applicability ORDER BY id").fetchall())
        contracts = rows_to_list(ctx.conn.execute("SELECT * FROM contract_obligations ORDER BY expiry_date").fetchall())
        filter_options = {
            "legal_entities": sorted({a["legal_entity"] for a in applicability}),
            "domains": sorted({a["domain"] for a in applicability}),
            "roles": sorted({a["role"] for a in applicability}),
        }
        return JsonResponse({
            "obligations": obligations,
            "applicability": applicability,
            "contracts": contracts,
            "filter_options": filter_options,
        })

    @router.post("/api/obligations")
    def create_obligation(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_OBLIGATION", "OBL-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Obligation title is required")

        oid = b.get("id") or new_id("OBL")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO obligations (id, title, source_document, clause, obligation_type, jurisdiction,
               effective_date, expiry_date, applicability_criteria, owner, version, status, summary,
               amendment_notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', 'active', ?, '', ?, ?)""",
            (
                oid,
                title,
                b.get("source_document") or "Internal / Regulatory Source",
                b.get("clause") or "General",
                b.get("obligation_type") or "regulatory",
                b.get("jurisdiction") or "Global",
                b.get("effective_date") or utc_today_str(),
                b.get("expiry_date") or None,
                b.get("applicability_criteria") or "All EDP domains in scope",
                b.get("owner") or ctx.persona["name"],
                b.get("summary") or title,
                now,
                now,
            ),
        )
        ctx.conn.execute(
            """INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at)
               VALUES (?, '1.0', 'Initial obligation registered', ?, ?, ?)""",
            (oid, b.get("effective_date") or utc_today_str(), ctx.persona["name"], now),
        )
        append_audit_log(
            ctx.conn,
            ctx.persona["name"],
            ctx.persona["role"],
            "OBLIGATION_CREATED",
            "obligation",
            oid,
            None,
            {"title": title, "type": b.get("obligation_type") or "regulatory"},
        )
        ctx.conn.commit()
        ob = row_to_dict(ctx.conn.execute("SELECT * FROM obligations WHERE id = ?", (oid,)).fetchone())
        return JsonResponse({"id": oid, "obligation": ob}, status=201)

    @router.post("/api/obligations/{id}/amend")
    def amend_obligation(ctx: RequestContext) -> JsonResponse:
        oid = ctx.params["id"]
        require_management_write(ctx.persona, ctx.conn, "AMEND_OBLIGATION", oid)
        b = ctx.body
        ob = row_to_dict(ctx.conn.execute("SELECT * FROM obligations WHERE id = ?", (oid,)).fetchone())
        if not ob:
            raise NotFoundError(f"Obligation '{oid}' not found")

        new_ver = b.get("new_version")
        if not new_ver:
            parts = str(ob["version"]).split(".")
            minor = int(parts[1]) + 1 if len(parts) > 1 and parts[1].isdigit() else 1
            new_ver = f"{parts[0]}.{minor}"

        notes = b.get("change_summary") or "Regulatory amendment recorded; mapped controls flagged for review."
        eff = b.get("effective_date") or utc_today_str()
        now = utc_now_iso()

        ctx.conn.execute(
            """UPDATE obligations SET version = ?, status = 'amended', effective_date = ?,
               amendment_notes = ?, updated_at = ? WHERE id = ?""",
            (new_ver, eff, notes, now, oid),
        )
        ctx.conn.execute(
            """INSERT INTO obligation_versions (obligation_id, version, change_summary, effective_date, changed_by, changed_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (oid, new_ver, notes, eff, ctx.persona["name"], now),
        )

        mapped_ids = [
            r["control_id"]
            for r in ctx.conn.execute(
                "SELECT control_id FROM control_obligation_map WHERE obligation_id = ?", (oid,)
            ).fetchall()
        ]
        for cid in mapped_ids:
            ctx.conn.execute(
                "UPDATE controls SET status = 'review_required', updated_at = ? WHERE id = ?",
                (now, cid),
            )

        append_audit_log(
            ctx.conn,
            ctx.persona["name"],
            ctx.persona["role"],
            "OBLIGATION_AMENDED",
            "obligation",
            oid,
            {"version": ob["version"], "status": ob["status"]},
            {"version": new_ver, "flagged_controls": mapped_ids, "change_summary": notes},
        )
        ctx.conn.commit()
        return JsonResponse({
            "obligation_id": oid,
            "version": new_ver,
            "new_version": new_ver,
            "flagged_controls": mapped_ids,
        })

    @router.post("/api/obligations/bulk-import")
    def bulk_import_obligations(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "BULK_IMPORT_OBLIGATIONS", "OBL-BULK")
        b = ctx.body
        csv_text = b.get("csv_text") or b.get("csv") or ""
        records = b.get("records") or []
        if csv_text and not records:
            reader = csv.DictReader(io.StringIO(csv_text.strip()))
            records = list(reader)
        if not records:
            raise ValidationError("Provide 'csv_text', 'csv', or 'records' array for bulk import")

        imported: list[str] = []
        rejected: list[dict[str, str]] = []
        now = utc_now_iso()
        for idx, rec in enumerate(records, start=1):
            try:
                validate_fields({k: v for k, v in rec.items() if k is not None})
            except ValidationError as exc:
                rejected.append({"row": str(idx), "reason": exc.message})
                continue
            title = (rec.get("title") or "").strip()
            if not title:
                rejected.append({"row": str(idx), "reason": "Missing required title"})
                continue
            oid = (rec.get("id") or "").strip() or new_id("OBL")
            try:
                ctx.conn.execute(
                    """INSERT INTO obligations (id, title, source_document, clause, obligation_type,
                       jurisdiction, effective_date, expiry_date, applicability_criteria, owner, version,
                       status, summary, amendment_notes, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, '1.0', 'active', ?, 'Bulk imported', ?, ?)""",
                    (
                        oid,
                        title,
                        rec.get("source_document") or "Bulk Imported Feed",
                        rec.get("clause") or "N/A",
                        rec.get("obligation_type") or "regulatory",
                        rec.get("jurisdiction") or "Global",
                        rec.get("effective_date") or utc_today_str(),
                        rec.get("applicability_criteria") or "Enterprise Data Platform",
                        rec.get("owner") or ctx.persona["name"],
                        rec.get("summary") or title,
                        now,
                        now,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                rejected.append({"row": str(idx), "reason": to_domain_error(exc).message})
                continue
            imported.append(oid)

        append_audit_log(
            ctx.conn,
            ctx.persona["name"],
            ctx.persona["role"],
            "OBLIGATIONS_BULK_IMPORTED",
            "obligation",
            "BULK",
            None,
            {"count": len(imported), "ids": imported, "rejected": len(rejected)},
        )
        ctx.conn.commit()
        return JsonResponse(
            {"imported_count": len(imported), "ids": imported, "created": imported, "rejected": rejected},
            status=201,
        )
