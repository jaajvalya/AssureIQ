"""M07 WORM Evidence Repository & SHA-256 Integrity Verification Routes."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.errors import ValidationError
from app.core.rbac import require_management_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.evidence_service import (
    UPLOADED_FILE_EVIDENCE,
    create_evidence_record,
    verify_all_evidence,
    verify_evidence_integrity,
)


def register_evidence_routes(router: Router) -> None:
    @router.get("/api/evidence")
    def list_evidence(ctx: RequestContext) -> JsonResponse:
        records = rows_to_list(ctx.conn.execute("SELECT * FROM evidence ORDER BY collected_at DESC").fetchall())
        stale_count = sum(1 for r in records if r["status"] == "stale")
        integrity_summary = verify_all_evidence(ctx.conn)
        controls = rows_to_list(ctx.conn.execute("SELECT id, title FROM controls ORDER BY id").fetchall())
        return JsonResponse({
            "evidence": records,
            "stale_count": stale_count,
            "integrity": integrity_summary,
            "controls": controls,
        })

    @router.post("/api/evidence")
    def post_evidence(ctx: RequestContext) -> JsonResponse:
        require_management_write(ctx.persona, ctx.conn, "CREATE_EVIDENCE", "EVD-NEW")
        b = ctx.body
        title = (b.get("title") or "").strip()
        if not title:
            raise ValidationError("Evidence title is required")
        if b.get("evidence_type") == UPLOADED_FILE_EVIDENCE:
            raise ValidationError("Upload the file on the Connectors page to record this type of evidence")
        evd_id, digest = create_evidence_record(
            ctx.conn,
            title=title,
            control_id=b.get("control_id") or "CTL-A01-01",
            obligation_ids=b.get("obligation_ids") or "OBL-001",
            period=b.get("period") or "2026-Q4",
            asset_refs=b.get("asset_refs") or "AST-001",
            evidence_type=b.get("evidence_type") or "Manual Upload",
            payload_content=b.get("payload_content") or '{"artifact":"verified"}',
            collector=ctx.persona["name"],
            retention_days=int(b.get("retention_days") or 365),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "EVIDENCE_COLLECTED",
            "evidence", evd_id, None, {"control_id": b.get("control_id") or "CTL-A01-01", "sha256": digest},
        )
        ctx.conn.commit()
        ev = row_to_dict(ctx.conn.execute("SELECT * FROM evidence WHERE id = ?", (evd_id,)).fetchone())
        return JsonResponse({"evidence": ev, "id": evd_id, "sha256_hash": digest}, status=201)

    @router.post("/api/evidence/{id}/verify")
    def post_verify_evidence(ctx: RequestContext) -> JsonResponse:
        res = verify_evidence_integrity(ctx.conn, ctx.persona, ctx.params["id"])
        return JsonResponse(res)
