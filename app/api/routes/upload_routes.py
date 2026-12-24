"""File upload & download routes (administrators only)."""

from __future__ import annotations

from app.api.router import BinaryResponse, JsonResponse, RequestContext, Router
from app.core.rbac import require_admin, require_admin_write
from app.services.upload_service import read_upload, save_upload


def register_upload_routes(router: Router) -> None:
    @router.post("/api/uploads")
    def post_upload(ctx: RequestContext) -> JsonResponse:
        require_admin_write(ctx.persona, ctx.conn, "UPLOAD_FILE", "FILE-NEW")
        saved = save_upload(
            ctx.conn, ctx.persona, filename=ctx.q("filename"), purpose=ctx.q("purpose"),
            control_id=ctx.q("control_id"), content=ctx.read_upload(),
        )
        return JsonResponse(saved, status=201)

    @router.get("/api/uploads/{file_id}/file")
    def get_upload(ctx: RequestContext) -> BinaryResponse:
        require_admin(ctx.persona)
        filename, content = read_upload(ctx.conn, ctx.params["file_id"])
        # Always sent as a plain download, so the browser never opens uploaded content on this site.
        return BinaryResponse(content, "application/octet-stream", filename=filename)
