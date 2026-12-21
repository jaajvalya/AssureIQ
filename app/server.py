"""Thin Runtime Entrypoint for AssureIQ EDP Compliance Platform.

Usage:
    python3 -m app.server
    PORT=8787 python3 -m app.server
"""

from __future__ import annotations

from app.api.http_server import create_server, run_server

__all__ = ["create_server", "run_server"]


if __name__ == "__main__":
    run_server()
