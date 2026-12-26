"""Enterprise Threaded HTTP Server & Static Asset Dispatcher for Attestra."""

from __future__ import annotations

import ipaddress
import json
import logging
import mimetypes
import re
import time
import uuid
from dataclasses import replace
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse, urlsplit

from app.api.router import BinaryResponse, Router
from app.api.routes import build_api_router
from app.api.routes.auth_routes import SESSION_COOKIE
from app.config import SETTINGS, Settings
from app.core.errors import ComplianceError, ValidationError
from app.core.logs import current_ip, current_user, log_request, start_logging
from app.db.connection import get_conn, get_db_path
from app.seed import seed_database
from app.services.log_export import EXPORTER
from app.services.scheduler import start_scheduler
from app.services.upload_service import MAX_UPLOAD_BYTES

logger = logging.getLogger("pramaan")

MAX_BODY_BYTES = 5 * 1024 * 1024
UPLOAD_PATH = "/api/uploads"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    # Views use inline style attributes, so styles need 'unsafe-inline'; scripts do not.
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'"
    ),
}


def _is_same_origin(origin: str, host_header: str) -> bool:
    try:
        return urlsplit(origin).netloc.lower() == host_header.lower()
    except ValueError:
        return False


def _is_trusted_host(host_header: str, allowed_hosts: tuple[str, ...]) -> bool:
    """Accept localhost, IP addresses and configured names; other names may be DNS rebinding."""
    try:
        hostname = (urlsplit(f"//{host_header}").hostname or "").lower()
    except ValueError:
        return False
    if hostname == "localhost" or hostname in allowed_hosts:
        return True
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return True


class AttestraHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler delegating /api/* to Router and static files to SETTINGS.static_dir."""

    server_version = "Attestra-Compliance-Platform/2.0"
    api_router: Router = build_api_router()
    static_dir: Path = SETTINGS.static_dir
    quiet_logs: bool = SETTINGS.quiet_logs
    allowed_hosts: tuple[str, ...] = SETTINGS.allowed_hosts
    timeout = 30  # Seconds before an idle or stalled connection is dropped.

    def log_message(self, format: str, *args: Any) -> None:
        if not self.quiet_logs:
            super().log_message(format, *args)

    def _session_token(self) -> str:
        try:
            morsel = SimpleCookie(self.headers.get("Cookie", "")).get(SESSION_COOKIE)
        except CookieError:
            return ""
        return morsel.value if morsel else ""

    def _check_request_source(self, method: str) -> None:
        """Reject requests that another website could have made the user's browser send."""
        host = self.headers.get("Host", "")
        if not _is_trusted_host(host, self.allowed_hosts):
            raise ComplianceError(
                "Host not allowed. Add it to PRAMAAN_ALLOWED_HOSTS to use this address.", 403, "HOST_NOT_ALLOWED"
            )
        origin = self.headers.get("Origin")
        if method != "GET" and origin is not None and not _is_same_origin(origin, host):
            raise ComplianceError("Cross-site requests are not allowed", 403, "CROSS_SITE_REQUEST")

    def _read_body(self, limit: int, content_type: str) -> bytes:
        raw_length = self.headers.get("Content-Length") or "0"
        if not re.fullmatch(r"[0-9]{1,18}", raw_length):
            raise ValidationError("Content-Length is not valid")
        length = int(raw_length)
        if length > limit:
            raise ComplianceError(f"Request body is too large. The limit is {limit // 1024 // 1024} MB.", 413, "BODY_TOO_LARGE")
        self.unread_bytes = 0
        if length == 0:
            return b""
        raw = self.rfile.read(length)
        # Browsers cannot send either accepted type from another site without a check this server refuses.
        if self.headers.get_content_type() != content_type:
            raise ComplianceError(f"Content-Type must be {content_type}", 415, "UNSUPPORTED_MEDIA_TYPE")
        return raw

    def _read_upload(self) -> bytes:
        return self._read_body(MAX_UPLOAD_BYTES, "application/octet-stream")

    def _discard_unread_upload(self) -> None:
        """Take in a refused upload without keeping it, so the browser receives the answer."""
        while self.unread_bytes > 0:
            chunk = self.rfile.read(min(self.unread_bytes, 64 * 1024))
            if not chunk:
                break
            self.unread_bytes -= len(chunk)

    def _read_json_body(self) -> dict[str, Any]:
        raw = self._read_body(MAX_BODY_BYTES, "application/json")
        if not raw:
            return {}
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            raise ValidationError("Request body is not valid JSON") from None
        if not isinstance(body, dict):
            raise ValidationError("Request body must be a JSON object")
        return body

    def _send_security_headers(self) -> None:
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)

    def send_response(self, code: int, message: str | None = None) -> None:
        self.sent_status = int(code)
        super().send_response(code, message)

    def _write_json(self, body: Any, status: int = 200, extra_headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(body, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self._send_security_headers()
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
            safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", resp.filename)
            self.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(resp.payload)

    def _serve_static(self, raw_path: str) -> None:
        rel = raw_path.lstrip("/")
        if not rel or rel == "/":
            rel = "index.html"
        target = (self.static_dir / rel).resolve()
        static_root = self.static_dir.resolve()
        if not target.is_relative_to(static_root) or not target.is_file():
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
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(data)

    def _handle_api(self, method: str) -> None:
        started = time.perf_counter()
        self.request_id = uuid.uuid4().hex[:12]
        self.sent_status = 0
        current_user.set("")
        current_ip.set(self.client_address[0])
        try:
            self._answer_api(method)
        finally:
            if self.sent_status:
                duration_ms = (time.perf_counter() - started) * 1000
                log_request(method, self.path.split("?")[0], self.sent_status, duration_ms, self.request_id)

    def _answer_api(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            self._check_request_source(method)
            body: dict[str, Any] = {}
            is_upload = method == "POST" and parsed.path.rstrip("/") == UPLOAD_PATH
            if is_upload:
                # The route reads the file itself, after checking who is asking.
                length = self.headers.get("Content-Length") or ""
                size = int(length) if re.fullmatch(r"[0-9]{1,18}", length) else 0
                self.unread_bytes = size if size <= MAX_UPLOAD_BYTES else 0
            elif method == "POST":
                body = self._read_json_body()
            response = self.api_router.dispatch(method, parsed.path, query, body, self._session_token(), self._read_upload)
            if is_upload:
                self._discard_unread_upload()
            if isinstance(response, BinaryResponse):
                self._write_binary(response)
            else:
                self._write_json(response.body, status=response.status, extra_headers=response.headers)
        except ComplianceError as exc:
            self._write_json(exc.to_dict(), status=exc.status_code)
        except (ConnectionError, TimeoutError):
            raise  # The client has gone; there is nobody to answer.
        except Exception:
            logger.exception(
                "Unhandled error on %s %s", method, self.path.split("?")[0],
                extra={"category": "request", "request_id": self.request_id, "username": current_user.get() or None},
            )
            message = f"Something went wrong on the server. Reference: {self.request_id}"
            self._write_json({"error": message, "code": "INTERNAL_ERROR"}, status=500)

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

    class ConfiguredHandler(AttestraHandler):
        api_router = build_api_router()
        static_dir = settings.static_dir
        quiet_logs = settings.quiet_logs
        allowed_hosts = settings.allowed_hosts

    return ThreadingHTTPServer((bind_host, bind_port), ConfiguredHandler)


def _print_sign_in_warnings(settings: Settings) -> None:
    conn = get_conn()
    try:
        has_password = conn.execute("SELECT 1 FROM auth_credentials LIMIT 1").fetchone()
    finally:
        conn.close()
    if not has_password:
        print("Nobody can sign in yet. Set the admin password with: make set-password")
    if settings.host not in ("127.0.0.1", "localhost", "::1") and not settings.cookie_secure:
        print("WARNING: other machines can reach this server. Put it behind HTTPS and set PRAMAAN_COOKIE_SECURE=1.")


def run_server(
    host: str | None = None,
    port: int | None = None,
    reseed: bool = False,
    quiet: bool = False,
) -> None:
    """Start the Attestra Enterprise HTTP server and block until KeyboardInterrupt."""
    settings = replace(
        SETTINGS,
        db_path=get_db_path(),
        host=host or SETTINGS.host,
        port=port if port is not None else SETTINGS.port,
        quiet_logs=quiet or SETTINGS.quiet_logs,
    )
    httpd = create_server(host=settings.host, port=settings.port, settings=settings, reseed=reseed)
    print(f"Attestra EDP Compliance Platform running at http://{settings.host}:{settings.port}")
    print(f"SQLite Database: {get_db_path()}")
    _print_sign_in_warnings(settings)
    print(f"Logs: {settings.log_dir / 'pramaan.log'}")
    stop_logging = start_logging(settings.log_dir)
    stop_scheduler = start_scheduler(settings.log_retention_days)
    # A database opened with --db is a copy or a test, so it must not overwrite the real one in MongoDB.
    stop_export = EXPORTER.start(settings.mongodb_uri if get_db_path() == SETTINGS.db_path else "", settings.mongodb_database)
    logger.info("Server started", extra={"category": "server"})
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Attestra server...")
        httpd.server_close()
    finally:
        stop_scheduler()
        logger.info("Server stopped", extra={"category": "server"})
        stop_export()
        stop_logging()
