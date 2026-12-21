"""Enterprise Threaded HTTP Server & Static Asset Dispatcher for AssureIQ."""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.api.router import BinaryResponse, JsonResponse, Router
from app.api.routes import build_api_router
from app.config import SETTINGS, Settings
from app.db.connection import get_db_path
from app.seed import seed_database


class AssureIQHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler delegating /api/* to Router and static files to SETTINGS.static_dir."""

    server_version = "AssureIQ-Compliance-Platform/2.0"
    api_router: Router = build_api_router()
    static_dir: Path = SETTINGS.static_dir
    quiet_logs: bool = SETTINGS.quiet_logs

    def log_message(self, format: str, *args: Any) -> None:
        if not self.quiet_logs:
            super().log_message(format, *args)

    def _persona_key(self) -> str:
        header_val = self.headers.get("X-AssureIQ-Role") or self.headers.get("X-AssureIQ-Persona") or "compliance"
        return header_val.strip().lower()

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _write_json(self, body: Any, status: int = 200, extra_headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(body, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _write_binary(self, resp: BinaryResponse) -> None:
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.content_type)
        self.send_header("Content-Length", str(len(resp.payload)))
        self.send_header("Cache-Control", "no-store")
        if resp.filename:
            self.send_header("Content-Disposition", f'attachment; filename="{resp.filename}"')
        self.end_headers()
        self.wfile.write(resp.payload)

    def _serve_static(self, raw_path: str) -> None:
        rel = raw_path.lstrip("/")
        if not rel or rel == "/":
            rel = "index.html"
        target = (self.static_dir / rel).resolve()
        static_root = self.static_dir.resolve()
        if not str(target).startswith(str(static_root)) or not target.is_file():
            target = static_root / "index.html"
        mime, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".js":
            mime = "application/javascript; charset=utf-8"
        elif target.suffix == ".css":
            mime = "text/css; charset=utf-8"
        elif not mime:
            mime = "application/octet-stream"
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _handle_api(self, method: str) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        body = self._read_json_body() if method in ("POST", "PUT", "PATCH") else {}
        try:
            response = self.api_router.dispatch(method, parsed.path, query, body, self._persona_key())
            if isinstance(response, BinaryResponse):
                self._write_binary(response)
            else:
                self._write_json(response.body, status=response.status, extra_headers=response.headers)
        except Exception as exc:  # pragma: no cover - defensive fallback
            self._write_json({"error": str(exc)}, status=500)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api("GET")
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api("POST")
            return
        self._write_json({"error": "POST only supported under /api/*"}, status=405)


def create_server(
    host: str | None = None,
    port: int | None = None,
    settings: Settings = SETTINGS,
    reseed: bool = False,
) -> ThreadingHTTPServer:
    """Initialize DB, configure handler, and return a ready ThreadingHTTPServer."""
    seed_database(force=reseed)
    bind_host = host if host is not None else settings.host
    bind_port = port if port is not None else settings.port

    class ConfiguredHandler(AssureIQHandler):
        api_router = build_api_router()
        static_dir = settings.static_dir
        quiet_logs = settings.quiet_logs

    return ThreadingHTTPServer((bind_host, bind_port), ConfiguredHandler)


def run_server(
    host: str | None = None,
    port: int | None = None,
    reseed: bool = False,
    quiet: bool = False,
) -> None:
    """Start the AssureIQ Enterprise HTTP server and block until KeyboardInterrupt."""
    settings = Settings(
        repo_root=SETTINGS.repo_root,
        data_dir=SETTINGS.data_dir,
        db_path=get_db_path(),
        static_dir=SETTINGS.static_dir,
        host=host or SETTINGS.host,
        port=port if port is not None else SETTINGS.port,
        quiet_logs=quiet or SETTINGS.quiet_logs,
    )
    httpd = create_server(host=settings.host, port=settings.port, settings=settings, reseed=reseed)
    print(f"AssureIQ EDP Compliance Platform running at http://{settings.host}:{settings.port}")
    print(f"SQLite Database: {get_db_path()}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AssureIQ server...")
        httpd.server_close()
