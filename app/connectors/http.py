"""Small HTTPS JSON client for connectors: no redirects, bounded size, retries when rate limited."""

from __future__ import annotations

import json
import time
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 20 * 1024 * 1024
MAX_RETRIES = 2
MAX_RETRY_WAIT_SECONDS = 15


class ConnectorError(Exception):
    """A connector problem worth showing to an administrator. Never contains a token."""

    def __init__(self, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.status = status


class _NoRedirect(HTTPRedirectHandler):
    """Redirects are refused because urllib would forward the token to the new address."""

    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


_opener = build_opener(_NoRedirect)

_STATUS_HINTS = {
    401: "The token was rejected. Check that it is correct and has not expired.",
    403: "The token does not have permission for this request.",
    404: "Not found. Check the address and scope, and that the token can see them.",
    429: "The system is limiting requests. Try again later.",
}


def _retry_wait(err: HTTPError, attempt: int) -> float:
    try:
        wait = float(err.headers.get("Retry-After") or 2**attempt)
    except ValueError:
        wait = 2.0**attempt
    return min(max(wait, 0.0), MAX_RETRY_WAIT_SECONDS)


_COMMON_HEADERS = {"Accept": "application/json", "User-Agent": "Attestra-GRC"}


def get_json(url: str, headers: dict[str, str], params: dict[str, Any] | None = None) -> Any:
    """GET a JSON document, or raise ConnectorError with a plain explanation."""
    full_url = f"{url}?{urlencode(params)}" if params else url
    return _send(Request(full_url, headers={**_COMMON_HEADERS, **headers}))


def post_form(url: str, fields: dict[str, str]) -> Any:
    """POST a form, used only to exchange a client secret for a short-lived token."""
    return _send(Request(url, data=urlencode(fields).encode(), headers=_COMMON_HEADERS, method="POST"))


def _send(request: Request) -> Any:
    host = urlsplit(request.full_url).hostname or "the server"
    for attempt in range(MAX_RETRIES + 1):
        try:
            with _opener.open(request, timeout=TIMEOUT_SECONDS) as resp:
                raw = resp.read(MAX_RESPONSE_BYTES + 1)
            break
        except HTTPError as err:
            err.close()
            if err.code in (429, 503) and attempt < MAX_RETRIES:
                time.sleep(_retry_wait(err, attempt))
                continue
            if 300 <= err.code < 400:
                raise ConnectorError(f"{host} redirected the request. Check the address, including https.", err.code) from None
            hint = _STATUS_HINTS.get(err.code, "The system could not answer the request.")
            raise ConnectorError(f"{host} answered HTTP {err.code}. {hint}", err.code) from None
        except (URLError, HTTPException, OSError) as err:
            reason = getattr(err, "reason", None) or type(err).__name__
            raise ConnectorError(f"Could not reach {host}: {reason}") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ConnectorError(f"{host} sent a response that is too large")
    try:
        return json.loads(raw)
    except ValueError:
        raise ConnectorError(f"{host} did not return JSON. The address may point to a sign-in page.") from None
