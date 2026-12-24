"""M15 Immutable Hash-Chained Audit Log Service (FR-047, NFR-06)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.core.crypto import sha256_hex, utc_now_iso

GENESIS_HASH = "0" * 64


def _canonical_entry(
    prev_hash: str,
    actor: str,
    actor_role: str,
    action: str,
    object_type: str,
    object_id: str,
    before_str: str | None,
    after_str: str | None,
    timestamp: str,
) -> str:
    return (
        f"{prev_hash}|{actor}|{actor_role}|{action}|{object_type}|{object_id}|"
        f"{before_str or ''}|{after_str or ''}|{timestamp}"
    )


def append_audit_log(
    conn: sqlite3.Connection,
    actor: str,
    actor_role: str,
    action: str,
    object_type: str,
    object_id: str,
    before: Any = None,
    after: Any = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Append an immutable, SHA-256 hash-chained entry to audit_log.

    The write lock is taken before reading the previous hash, so parallel requests cannot both
    link to the same entry and fork the chain. A transaction already open here began with a write
    and therefore holds the lock.
    """
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    ts = timestamp or utc_now_iso()
    row = conn.execute("SELECT entry_hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev_hash = row["entry_hash"] if row else GENESIS_HASH
    before_str = json.dumps(before, sort_keys=True) if before is not None else None
    after_str = json.dumps(after, sort_keys=True) if after is not None else None
    entry_hash = sha256_hex(
        _canonical_entry(prev_hash, actor, actor_role, action, object_type, object_id, before_str, after_str, ts)
    )
    cur = conn.execute(
        """
        INSERT INTO audit_log (actor, actor_role, action, object_type, object_id, before_json, after_json, timestamp, prev_hash, entry_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (actor, actor_role, action, object_type, object_id, before_str, after_str, ts, prev_hash, entry_hash),
    )
    return {
        "seq": cur.lastrowid,
        "actor": actor,
        "actor_role": actor_role,
        "action": action,
        "object_type": object_type,
        "object_id": object_id,
        "timestamp": ts,
        "prev_hash": prev_hash,
        "entry_hash": entry_hash,
    }


def verify_audit_chain(conn: sqlite3.Connection) -> dict[str, Any]:
    """Verify 100% hash-chain integrity across every audit_log row (NFR-06)."""
    rows = conn.execute("SELECT * FROM audit_log ORDER BY seq ASC").fetchall()
    prev_hash = GENESIS_HASH
    broken: list[int] = []
    for r in rows:
        expected = sha256_hex(
            _canonical_entry(
                r["prev_hash"],
                r["actor"],
                r["actor_role"],
                r["action"],
                r["object_type"],
                r["object_id"],
                r["before_json"],
                r["after_json"],
                r["timestamp"],
            )
        )
        if r["prev_hash"] != prev_hash or r["entry_hash"] != expected:
            broken.append(r["seq"])
        prev_hash = r["entry_hash"]
    return {
        "verified": len(broken) == 0,
        "total_entries": len(rows),
        "broken_sequences": broken,
        "head_hash": prev_hash,
        "checked_at": utc_now_iso(),
    }
