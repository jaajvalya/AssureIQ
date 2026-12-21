"""Cryptographic hashing, canonical timestamps, and structured ID helpers."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def utc_offset_iso(hours: float = 0, days: float = 0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days, hours=hours)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_offset_date(days: int = 0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(days=days)
    return dt.strftime("%Y-%m-%d")


def sha256_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def new_id(prefix: str, length: int = 6) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:length].upper()}"
