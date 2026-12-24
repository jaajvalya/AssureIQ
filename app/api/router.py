"""Declarative Enterprise HTTP Router with Regex Path Binding & Structured Responses."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable

from app.core.errors import ComplianceError
from app.core.logs import current_user
from app.core.validation import validate_fields
from app.db.connection import get_conn
from app.db.integrity import to_domain_error
from app.services.auth_service import resolve_session


@dataclass(frozen=True)
class JsonResponse:
    body: Any
    status: int = 200
    headers: dict[str, str] | None = None


@dataclass(frozen=True)
class BinaryResponse:
    payload: bytes
    content_type: str
    status: int = 200
    filename: str | None = None


@dataclass
class RequestContext:
    method: str
    path: str
    query: dict[str, list[str]]
    params: dict[str, str]
    body: dict[str, Any]
    session_token: str
    persona: dict[str, Any]
    conn: sqlite3.Connection
    read_upload: Callable[[], bytes] = bytes  # Reads the uploaded file; call it after the access check.

    def q(self, key: str, default: str = "") -> str:
        vals = self.query.get(key)
        return vals[0] if vals else default


# Who may call a route: "user" (default) needs a signed-in user, "password_change" also admits
# users who still have to replace a temporary password, and "public" needs no sign-in.
ACCESS_LEVELS = frozenset({"user", "password_change", "public"})

RouteHandler = Callable[[RequestContext], JsonResponse | BinaryResponse | dict[str, Any]]


class Router:
    """Lightweight, zero-dependency REST API router supporting method + regex routes."""

    def __init__(self) -> None:
        self._routes: list[tuple[str, re.Pattern[str], RouteHandler, str]] = []

    def add(self, method: str, pattern: str, handler: RouteHandler, access: str = "user") -> None:
        """Register a route pattern (e.g. '/api/obligations/{id}/amend')."""
        if access not in ACCESS_LEVELS:
            raise ValueError(f"Unknown access level: {access}")
        regex_str = "^" + re.sub(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", r"(?P<\1>[^/]+)", pattern) + "$"
        self._routes.append((method.upper(), re.compile(regex_str), handler, access))

    def get(self, pattern: str, access: str = "user") -> Callable[[RouteHandler], RouteHandler]:
        def decorator(fn: RouteHandler) -> RouteHandler:
            self.add("GET", pattern, fn, access)
            return fn
        return decorator

    def post(self, pattern: str, access: str = "user") -> Callable[[RouteHandler], RouteHandler]:
        def decorator(fn: RouteHandler) -> RouteHandler:
            self.add("POST", pattern, fn, access)
            return fn
        return decorator

    def dispatch(
        self,
        method: str,
        path: str,
        query: dict[str, list[str]],
        body: dict[str, Any],
        session_token: str = "",
        read_upload: Callable[[], bytes] = bytes,
    ) -> JsonResponse | BinaryResponse:
        normalized_path = path.rstrip("/") or "/"
        upper_method = method.upper()
        matched_handler: RouteHandler | None = None
        matched_params: dict[str, str] = {}
        access = "user"

        for route_method, regex, handler, route_access in self._routes:
            if route_method != upper_method:
                continue
            m = regex.match(normalized_path)
            if m:
                matched_handler = handler
                matched_params = m.groupdict()
                access = route_access
                break

        if matched_handler is None:
            return JsonResponse({"error": f"Unknown endpoint: {upper_method} {normalized_path}"}, status=404)

        conn = get_conn()
        try:
            persona: dict[str, Any] = {}
            if access != "public":
                persona = resolve_session(conn, session_token) or {}
                if not persona:
                    raise ComplianceError("Sign in to continue", 401, "SIGN_IN_REQUIRED")
                current_user.set(persona["username"])
                if persona["must_change_password"] and access != "password_change":
                    raise ComplianceError("Choose a new password to continue", 403, "PASSWORD_CHANGE_REQUIRED")
            validate_fields(body)
            ctx = RequestContext(
                method=upper_method,
                path=normalized_path,
                query=query,
                params=matched_params,
                body=body,
                session_token=session_token,
                persona=persona,
                conn=conn,
                read_upload=read_upload,
            )
            result = matched_handler(ctx)
            if isinstance(result, (JsonResponse, BinaryResponse)):
                return result
            return JsonResponse(result, status=200)
        except ComplianceError as exc:
            return JsonResponse(exc.to_dict(), status=exc.status_code)
        except sqlite3.IntegrityError as exc:
            error = to_domain_error(exc)
            return JsonResponse(error.to_dict(), status=error.status_code)
        finally:
            conn.close()
