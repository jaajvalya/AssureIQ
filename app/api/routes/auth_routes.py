"""Sign-in, sign-out, current user, favourites & password change routes."""

from __future__ import annotations

from typing import Any

from app.api.router import JsonResponse, RequestContext, Router
from app.config import SETTINGS
from app.core.errors import ValidationError
from app.services.auth_service import SESSION_MAX_SECONDS, change_own_password, sign_in, sign_out
from app.services.favourites_service import list_favourites, set_favourite
from app.services.workspace_service import get_workspace

SESSION_COOKIE = "pramaan_session"

_PUBLIC_USER_FIELDS = (
    "username", "name", "title", "role", "persona_name", "accent_color", "landing_route",
    "readonly_management", "can_write_auditor_findings", "can_manage_admin", "must_change_password",
)


def _session_cookie(token: str, max_age: int) -> dict[str, str]:
    secure = "; Secure" if SETTINGS.cookie_secure else ""
    return {"Set-Cookie": f"{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Strict{secure}"}


def _user_payload(principal: dict[str, Any]) -> dict[str, Any]:
    return {"user": {field: principal[field] for field in _PUBLIC_USER_FIELDS}}


def register_auth_routes(router: Router) -> None:
    @router.post("/api/auth/login", access="public")
    def login(ctx: RequestContext) -> JsonResponse:
        username = ctx.body.get("username") or ""
        password = ctx.body.get("password") or ""
        if not username.strip() or not password:
            raise ValidationError("Enter your username and password")
        token, principal = sign_in(ctx.conn, username, password, ctx.session_token)
        return JsonResponse(_user_payload(principal), headers=_session_cookie(token, SESSION_MAX_SECONDS))

    @router.post("/api/auth/logout", access="public")
    def logout(ctx: RequestContext) -> JsonResponse:
        sign_out(ctx.conn, ctx.session_token)
        return JsonResponse({"signed_out": True}, headers=_session_cookie("", 0))

    @router.get("/api/auth/me", access="password_change")
    def current_user(ctx: RequestContext) -> JsonResponse:
        workspace = get_workspace(ctx.conn)
        return JsonResponse({
            **_user_payload(ctx.persona),
            "favourites": list_favourites(ctx.conn, ctx.persona),
            "workspace": {"name": workspace["name"], "sample_data": workspace["sample_data"]},
        })

    @router.post("/api/auth/favourites")
    def update_favourite(ctx: RequestContext) -> JsonResponse:
        favourite = ctx.body.get("favourite")
        if not isinstance(favourite, bool):
            raise ValidationError("favourite must be true or false")
        return JsonResponse({"favourites": set_favourite(ctx.conn, ctx.persona, ctx.body.get("page") or "", favourite)})

    @router.post("/api/auth/change-password", access="password_change")
    def change_password(ctx: RequestContext) -> JsonResponse:
        token = change_own_password(
            ctx.conn, ctx.persona, ctx.body.get("current_password") or "", ctx.body.get("new_password") or ""
        )
        return JsonResponse({"changed": True}, headers=_session_cookie(token, SESSION_MAX_SECONDS))
