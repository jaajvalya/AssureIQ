"""Connector settings, connection tests, syncs, synced records & application log routes (administrators only)."""

from __future__ import annotations

from app.api.router import JsonResponse, RequestContext, Router
from app.core.rbac import require_admin, require_admin_write
from app.db.connection import rows_to_list
from app.services.connector_service import describe_connectors, get_definition, start_sync, test_connector, update_connector
from app.services.upload_service import LIST_COLUMNS, list_uploads
from app.services.log_export import EXPORTER

RECORD_LIMIT = 200
RUN_LIMIT = 50
LOG_LIMIT = 200
UPLOAD_LIMIT = 100


def _like(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def register_connector_routes(router: Router) -> None:
    @router.get("/api/connectors")
    def list_connectors(ctx: RequestContext) -> JsonResponse:
        require_admin(ctx.persona)
        runs = ctx.conn.execute("SELECT * FROM connector_runs ORDER BY started_at DESC, rowid DESC LIMIT ?", (RUN_LIMIT,))
        controls = ctx.conn.execute("SELECT id, title FROM controls WHERE status != 'retired' ORDER BY id")
        return JsonResponse({
            "connectors": describe_connectors(ctx.conn),
            "runs": rows_to_list(runs.fetchall()),
            "controls": rows_to_list(controls.fetchall()),
            "uploads": list_uploads(ctx.conn, UPLOAD_LIMIT),
            "upload_columns": {purpose: list(columns) for purpose, columns in LIST_COLUMNS.items()},
        })

    @router.post("/api/connectors/{connector_id}/update")
    def save_connector(ctx: RequestContext) -> JsonResponse:
        connector_id = ctx.params["connector_id"]
        require_admin_write(ctx.persona, ctx.conn, "UPDATE_CONNECTOR", connector_id)
        update_connector(ctx.conn, ctx.persona, connector_id, ctx.body)
        return JsonResponse({"id": connector_id, "status": "saved"})

    @router.post("/api/connectors/{connector_id}/test")
    def run_test(ctx: RequestContext) -> JsonResponse:
        connector_id = ctx.params["connector_id"]
        require_admin_write(ctx.persona, ctx.conn, "TEST_CONNECTOR", connector_id)
        return JsonResponse({"run": test_connector(ctx.conn, ctx.persona, connector_id)})

    @router.post("/api/connectors/{connector_id}/sync")
    def run_sync(ctx: RequestContext) -> JsonResponse:
        connector_id = ctx.params["connector_id"]
        require_admin_write(ctx.persona, ctx.conn, "SYNC_CONNECTOR", connector_id)
        return JsonResponse({"run_id": start_sync(ctx.conn, ctx.persona, connector_id)}, status=202)

    @router.get("/api/connectors/{connector_id}/records")
    def list_records(ctx: RequestContext) -> JsonResponse:
        require_admin(ctx.persona)
        connector_id = get_definition(ctx.params["connector_id"]).id
        like = _like(ctx.q("q"))
        where = "connector_id = ? AND (title LIKE ? ESCAPE '\\' OR external_id LIKE ? ESCAPE '\\')"
        args = (connector_id, like, like)
        rows = ctx.conn.execute(
            f"SELECT * FROM connector_records WHERE {where} ORDER BY present DESC, record_type, external_id LIMIT ?",
            (*args, RECORD_LIMIT),
        )
        total = ctx.conn.execute(f"SELECT COUNT(*) FROM connector_records WHERE {where}", args).fetchone()[0]
        return JsonResponse({"records": rows_to_list(rows.fetchall()), "total": total})

    @router.get("/api/logs")
    def list_logs(ctx: RequestContext) -> JsonResponse:
        require_admin(ctx.persona)
        clauses, args = ["1 = 1"], []
        if ctx.q("level"):
            clauses.append("level = ?")
            args.append(ctx.q("level").upper())
        if ctx.q("category"):
            clauses.append("category = ?")
            args.append(ctx.q("category"))
        else:
            clauses.append("category != 'view'")  # Page views would bury everything else.
        if ctx.q("q"):
            clauses.append("(message LIKE ? ESCAPE '\\' OR username LIKE ? ESCAPE '\\' OR request_id = ? OR ip_address = ?)")
            args += [_like(ctx.q("q")), _like(ctx.q("q")), ctx.q("q"), ctx.q("q")]
        if ctx.q("before").isdecimal() and len(ctx.q("before")) <= 18:
            clauses.append("id < ?")
            args.append(int(ctx.q("before")))
        rows = rows_to_list(ctx.conn.execute(
            f"SELECT * FROM app_logs WHERE {' AND '.join(clauses)} ORDER BY id DESC LIMIT ?", (*args, LOG_LIMIT + 1)
        ).fetchall())
        return JsonResponse({"logs": rows[:LOG_LIMIT], "has_more": len(rows) > LOG_LIMIT, "mongodb": EXPORTER.status(ctx.conn)})
