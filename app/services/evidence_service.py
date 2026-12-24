"""M07 Tamper-Evident Evidence Service (FR-026..FR-029)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import SETTINGS
from app.core.crypto import new_id, sha256_hex, utc_now_iso
from app.core.errors import NotFoundError
from app.db.audit_log import append_audit_log

# Evidence of this type points at a row in uploaded_files, whose content is checked as well.
UPLOADED_FILE_EVIDENCE = "Uploaded File"


def compute_evidence_hash(
    evidence_id: str,
    control_id: str,
    payload_content: str,
    collector: str,
    collected_at: str,
) -> str:
    return sha256_hex(f"{evidence_id}|{control_id}|{payload_content}|{collector}|{collected_at}")


def create_evidence_record(
    conn: sqlite3.Connection,
    *,
    title: str,
    control_id: str,
    obligation_ids: str,
    period: str,
    asset_refs: str,
    evidence_type: str,
    payload_content: str,
    collector: str,
    retention_days: int = 365,
    expiry_days: int = 90,
) -> tuple[str, str]:
    """Hash and persist an immutable evidence item; returns (evidence_id, sha256_hash)."""
    now = utc_now_iso()
    evd_id = new_id("EVD", 6)
    safe_retention = max(SETTINGS.ai_deployer_min_retention_days, int(retention_days))
    digest = compute_evidence_hash(evd_id, control_id, payload_content, collector, now)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=expiry_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        """INSERT INTO evidence (id, title, control_id, obligation_ids, period, asset_refs, evidence_type,
           payload_content, sha256_hash, collector, collected_at, expires_at, retention_days, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'valid')""",
        (
            evd_id,
            title,
            control_id,
            obligation_ids,
            period,
            asset_refs,
            evidence_type,
            payload_content,
            digest,
            collector,
            now,
            expires_at,
            safe_retention,
        ),
    )
    return evd_id, digest


def create_control_evidence(
    conn: sqlite3.Connection, *, control_id: str, title: str, evidence_type: str, payload_content: str, collector: str
) -> str:
    """Save evidence for a control in the current quarter, linked to the obligations the control covers."""
    today = datetime.now(timezone.utc)
    obligations = conn.execute(
        "SELECT obligation_id FROM control_obligation_map WHERE control_id = ? ORDER BY obligation_id", (control_id,)
    ).fetchall()
    evidence_id, _ = create_evidence_record(
        conn, title=title, control_id=control_id, obligation_ids=", ".join(o["obligation_id"] for o in obligations),
        period=f"{today.year}-Q{(today.month - 1) // 3 + 1}", asset_refs="", evidence_type=evidence_type,
        payload_content=payload_content, collector=collector,
    )
    return evidence_id


def _uploaded_file_intact(conn: sqlite3.Connection, ev: sqlite3.Row) -> bool:
    """For an uploaded file, check that the stored file is still the one the evidence describes."""
    if ev["evidence_type"] != UPLOADED_FILE_EVIDENCE:
        return True
    row = conn.execute("SELECT content FROM uploaded_files WHERE evidence_id = ?", (ev["id"],)).fetchone()
    return row is not None and hashlib.sha256(row["content"]).hexdigest() == json.loads(ev["payload_content"])["sha256"]


def verify_evidence_integrity(
    conn: sqlite3.Connection,
    persona: dict[str, Any],
    evidence_id: str,
) -> dict[str, Any]:
    """Recompute SHA-256 hash of a stored evidence record to detect tampering (FR-027)."""
    ev = conn.execute("SELECT * FROM evidence WHERE id = ?", (evidence_id,)).fetchone()
    if not ev:
        raise NotFoundError(f"Evidence {evidence_id} not found")
    computed = compute_evidence_hash(
        ev["id"], ev["control_id"], ev["payload_content"], ev["collector"], ev["collected_at"]
    )
    intact = computed == ev["sha256_hash"] and _uploaded_file_intact(conn, ev)
    append_audit_log(
        conn,
        persona["name"],
        persona["role"],
        "EVIDENCE_INTEGRITY_VERIFIED",
        "evidence",
        evidence_id,
        None,
        {"intact": intact, "sha256": computed},
    )
    conn.commit()
    return {
        "evidence_id": evidence_id,
        "intact": intact,
        "stored_hash": ev["sha256_hash"],
        "computed_hash": computed,
        "verified_at": utc_now_iso(),
    }


def verify_all_evidence(conn: sqlite3.Connection, include_files: bool = False) -> dict[str, Any]:
    """Verify every evidence item. include_files also reads each uploaded file, which is slower."""
    rows = conn.execute("SELECT * FROM evidence ORDER BY id ASC").fetchall()
    tampered: list[str] = []
    for ev in rows:
        expected = compute_evidence_hash(
            ev["id"], ev["control_id"], ev["payload_content"], ev["collector"], ev["collected_at"]
        )
        if expected != ev["sha256_hash"] or (include_files and not _uploaded_file_intact(conn, ev)):
            tampered.append(ev["id"])
    return {
        "verified": len(tampered) == 0,
        "total_items": len(rows),
        "tampered_ids": tampered,
        "checked_at": utc_now_iso(),
    }
