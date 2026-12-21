"""Declarative Enterprise HTTP Router with Regex Path Binding & Structured Responses."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable

from app.core.errors import ComplianceError, NotFoundError
from app.core.rbac import get_persona
from app.db.connection import get_conn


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
    persona_key: str
    persona: dict[str, Any]
    conn: sqlite3.Connection

    def q(self, key: str, default: str = "") -> str:
        vals = self.query.get(key)
        return vals[0] if vals else default


RouteHandler = Callable[[RequestContext], JsonResponse | BinaryResponse | dict[str, Any]]


class Router:
    """Lightweight, zero-dependency REST API router supporting method + regex routes."""

    def __init__(self) -> None:
        self._routes: list[tuple[str, re.Pattern[str], RouteHandler]] = []

    def add(self, method: str, pattern: str, handler: RouteHandler) -> None:
        """Register a route pattern (e.g. '/api/obligations/{id}/amend')."""
        regex_str = "^" + re.sub(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", r"(?P<\1>[^/]+)", pattern) + "$"
        self._routes.append((method.upper(), re.compile(regex_str), handler))

    def get(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(fn: RouteHandler) -> RouteHandler:
            self.add("GET", pattern, fn)
            return fn
        return decorator

    def post(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(fn: RouteHandler) -> RouteHandler:
            self.add("POST", pattern, fn)
            return fn
        return decorator

    def dispatch(
        self,
        method: str,
        path: str,
        query: dict[str, list[str]],
        body: dict[str, Any],
        persona_key: str,
    ) -> JsonResponse | BinaryResponse:
        normalized_path = path.rstrip("/") or "/"
        upper_method = method.upper()
        matched_handler: RouteHandler | None = None
        matched_params: dict[str, str] = {}

        for route_method, regex, handler in self._routes:
            if route_method != upper_method:
                continue
            m = regex.match(normalized_path)
            if m:
                matched_handler = handler
                matched_params = m.groupdict()
                break

        if matched_handler is None:
            return JsonResponse({"error": f"Unknown endpoint: {upper_method} {normalized_path}"}, status=404)

        conn = get_conn()
        try:
            ctx = RequestContext(
                method=upper_method,
                path=normalized_path,
                query=query,
                params=matched_params,
                body=body,
                persona_key=persona_key,
                persona=get_persona(persona_key),
                conn=conn,
            )
            result = matched_handler(ctx)
            if isinstance(result, (JsonResponse, BinaryResponse)):
                return result
            return JsonResponse(result, status=200)
        except ComplianceError as exc:
            return JsonResponse(exc.to_dict(), status=exc.status_code)
        except NotFoundError as exc:
            return JsonResponse(exc.to_dict(), status=404)
        finally:
            conn.close()
