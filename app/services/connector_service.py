"""Connector settings, sync runs and the rules that turn synced records into GRC records."""

from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

from app.connectors.clients import CONNECTORS, ConnectorDefinition, SourceRecord, Target, is_valid_setting
from app.connectors.http import ConnectorError
from app.core.crypto import new_id, sha256_hex, utc_now_iso
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.db.audit_log import append_audit_log
from app.db.connection import get_conn
from app.services.evidence_service import create_evidence_record

logger = logging.getLogger("pramaan")

SYSTEM_ACTOR = {"name": "Connector Scheduler", "role": "system"}
STALE_RUN_MINUTES = 60
SCHEDULE_CHOICES = (0, 60, 360, 1440)

_JIRA_SEVERITY = {
    "blocker": "critical", "critical": "critical", "highest": "critical",
    "high": "high", "medium": "medium", "low": "low", "lowest": "low",
}
# A finished Jira issue still needs an independent retest before it can be closed here.
_JIRA_STATUS = {"new": "open", "indeterminate": "in_progress", "done": "pending_retest"}
_ZONES = {"bronze": "raw", "raw": "raw", "silver": "curated", "curated": "curated", "gold": "consumption"}


def _iso_minutes_ago(minutes: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_definition(connector_id: str) -> ConnectorDefinition:
    definition = CONNECTORS.get(connector_id)
    if definition is None:
        raise NotFoundError(f"Connector '{connector_id}' not found")
    return definition


def ensure_connectors(conn: sqlite3.Connection, now: str) -> None:
    """Create a blank settings row for every connector, and close runs cut off by a restart."""
    conn.executemany(
        "INSERT OR IGNORE INTO connectors (id, updated_by, updated_at) VALUES (?, 'system', ?)",
        [(connector_id, now) for connector_id in CONNECTORS],
    )


def close_interrupted_runs(conn: sqlite3.Connection) -> None:
    conn.execute(
        "UPDATE connector_runs SET status = 'failed', finished_at = ?, message = 'The server stopped during this run.' "
        "WHERE status = 'running'",
        (utc_now_iso(),),
    )
    conn.commit()


def _load(conn: sqlite3.Connection, connector_id: str) -> dict[str, Any]:
    row = dict(conn.execute("SELECT * FROM connectors WHERE id = ?", (connector_id,)).fetchone())
    row["settings"] = json.loads(row.pop("settings_json"))
    return row


def _missing(definition: ConnectorDefinition, row: dict[str, Any]) -> list[str]:
    missing = [] if row["base_url"] else ["Address"]
    return missing + [f.label for f in definition.fields if not row["settings"].get(f.key)]


def _target(definition: ConnectorDefinition, row: dict[str, Any]) -> Target:
    missing = _missing(definition, row)
    if missing:
        raise ConnectorError(f"Not configured yet. Add: {', '.join(missing)}.")
    token = os.environ.get(definition.token_env, "").strip()
    if not token:
        raise ConnectorError(f"No token found. Set {definition.token_env} on the server and restart it.")
    # A stray space or line break would otherwise surface the token in an error message.
    if not token.isascii() or not token.isprintable() or " " in token:
        raise ConnectorError(f"The token in {definition.token_env} contains spaces or invalid characters. Set it again.")
    return Target(row["base_url"], row["settings"], token)


def describe_connectors(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Everything the Connectors page needs. Tokens are only ever reported as present or absent."""
    result = []
    for definition in CONNECTORS.values():
        row = _load(conn, definition.id)
        last = conn.execute(
            "SELECT * FROM connector_runs WHERE connector_id = ? ORDER BY started_at DESC, rowid DESC LIMIT 1", (definition.id,)
        ).fetchone()
        last_success = conn.execute(
            "SELECT MAX(finished_at) AS t FROM connector_runs WHERE connector_id = ? AND run_type = 'sync' AND status = 'success'",
            (definition.id,),
        ).fetchone()["t"]
        has_token = bool(os.environ.get(definition.token_env, "").strip())
        if _missing(definition, row):
            status = "not_configured"
        elif not has_token:
            status = "token_missing"
        elif last is None:
            status = "ready"
        else:
            status = {"running": "running", "failed": "error"}.get(last["status"], "connected")
        result.append({
            "id": definition.id, "name": definition.name, "purpose": definition.purpose, "feeds": definition.feeds,
            "url_placeholder": definition.url_placeholder, "token_env": definition.token_env,
            "token_help": definition.token_help, "has_token": has_token, "status": status,
            "missing": _missing(definition, row), "base_url": row["base_url"], "settings": row["settings"],
            "fields": [{"key": f.key, "label": f.label, "placeholder": f.placeholder, "help": f.help} for f in definition.fields],
            "schedule_minutes": row["schedule_minutes"], "control_id": row["control_id"],
            "last_run": dict(last) if last else None, "last_success_at": last_success,
            "record_count": conn.execute(
                "SELECT COUNT(*) FROM connector_records WHERE connector_id = ? AND present = 1", (definition.id,)
            ).fetchone()[0],
        })
    return result


def _clean_base_url(definition: ConnectorDefinition, value: str) -> str:
    value = value.strip().rstrip("/")
    if value and not re.fullmatch(definition.url_pattern, value):
        raise ValidationError(f"Address is not in the expected format, for example: {definition.url_placeholder}")
    return value


def update_connector(conn: sqlite3.Connection, actor: dict[str, Any], connector_id: str, body: dict[str, Any]) -> None:
    definition = get_definition(connector_id)
    before = _load(conn, connector_id)
    base_url = _clean_base_url(definition, body.get("base_url") or "") if "base_url" in body else before["base_url"]

    settings = dict(before["settings"])
    supplied = body.get("settings") or {}
    known = {f.key: f for f in definition.fields}
    for key, value in supplied.items():
        if key not in known:
            raise ValidationError(f"Unknown setting: {key}")
        if not isinstance(value, str):
            raise ValidationError(f"{known[key].label} must be text")
        value = value.strip()
        if value and not is_valid_setting(known[key], value):
            raise ValidationError(f"{known[key].label} is not in the expected format, for example: {known[key].placeholder}")
        settings[key] = value

    schedule = int(body.get("schedule_minutes") if body.get("schedule_minutes") not in (None, "") else before["schedule_minutes"])
    if schedule not in SCHEDULE_CHOICES:
        raise ValidationError(f"schedule_minutes must be one of {SCHEDULE_CHOICES}")

    control_id = (body.get("control_id") or "").strip() if "control_id" in body else before["control_id"]
    if control_id and not conn.execute("SELECT 1 FROM controls WHERE id = ?", (control_id,)).fetchone():
        raise ValidationError(f"Control '{control_id}' does not exist")

    conn.execute(
        """UPDATE connectors SET base_url = ?, settings_json = ?, schedule_minutes = ?, control_id = ?,
           last_evidence_hash = CASE WHEN control_id = ? THEN last_evidence_hash ELSE '' END,
           updated_by = ?, updated_at = ? WHERE id = ?""",
        (base_url, json.dumps(settings), schedule, control_id, control_id, actor["name"], utc_now_iso(), connector_id),
    )
    after = _load(conn, connector_id)
    fields = ("base_url", "settings", "schedule_minutes", "control_id")
    append_audit_log(
        conn, actor["name"], actor["role"], "CONNECTOR_UPDATED", "connector", connector_id,
        {f: before[f] for f in fields}, {f: after[f] for f in fields},
    )
    conn.commit()


def _start_run(conn: sqlite3.Connection, connector_id: str, run_type: str, trigger: str, actor: dict[str, Any]) -> str:
    """Record a new run, refusing to start while another run of the same connector is active."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "UPDATE connector_runs SET status = 'failed', finished_at = ?, message = 'The run took too long and was abandoned.' "
            "WHERE connector_id = ? AND status = 'running' AND started_at < ?",
            (utc_now_iso(), connector_id, _iso_minutes_ago(STALE_RUN_MINUTES)),
        )
        if conn.execute("SELECT 1 FROM connector_runs WHERE connector_id = ? AND status = 'running'", (connector_id,)).fetchone():
            raise ConflictError("This connector is already running. Wait for it to finish.")
        run_id = new_id("RUN", 10)
        conn.execute(
            """INSERT INTO connector_runs (id, connector_id, run_type, trigger_type, triggered_by, started_at, status)
               VALUES (?, ?, ?, ?, ?, ?, 'running')""",
            (run_id, connector_id, run_type, trigger, actor["name"], utc_now_iso()),
        )
        conn.commit()
        return run_id
    except BaseException:
        conn.rollback()
        raise


def _finish_run(conn: sqlite3.Connection, run_id: str, status: str, message: str, counts: dict[str, int] | None = None) -> None:
    c = counts or {}
    conn.execute(
        """UPDATE connector_runs SET status = ?, finished_at = ?, message = ?, records_read = ?, records_created = ?,
           records_updated = ?, records_removed = ? WHERE id = ?""",
        (status, utc_now_iso(), message, c.get("read", 0), c.get("created", 0), c.get("updated", 0), c.get("removed", 0), run_id),
    )


def _run_details(conn: sqlite3.Connection, run_id: str) -> dict[str, Any]:
    return dict(conn.execute("SELECT * FROM connector_runs WHERE id = ?", (run_id,)).fetchone())


def _log(level: int, connector_id: str, message: str) -> None:
    logger.log(level, "%s: %s", CONNECTORS[connector_id].name, message, extra={"category": "connector"})


def test_connector(conn: sqlite3.Connection, actor: dict[str, Any], connector_id: str) -> dict[str, Any]:
    definition = get_definition(connector_id)
    run_id = _start_run(conn, connector_id, "test", "manual", actor)
    try:
        message = definition.test(_target(definition, _load(conn, connector_id)))
        status = "success"
    except ConnectorError as err:
        message, status = str(err), "failed"
    except Exception:
        logger.exception("Unexpected error testing %s", connector_id, extra={"category": "connector"})
        message, status = "Unexpected answer from the system. Details are on the Logs page.", "failed"
    _finish_run(conn, run_id, status, message)
    conn.commit()
    _log(logging.INFO if status == "success" else logging.WARNING, connector_id, f"connection test {status}. {message}")
    return _run_details(conn, run_id)


def start_sync(conn: sqlite3.Connection, actor: dict[str, Any], connector_id: str) -> str:
    """Begin a sync in the background and return its run ID."""
    get_definition(connector_id)
    run_id = _start_run(conn, connector_id, "sync", "manual", actor)
    append_audit_log(conn, actor["name"], actor["role"], "CONNECTOR_SYNC_STARTED", "connector", connector_id, None, {"run_id": run_id})
    conn.commit()
    threading.Thread(target=execute_sync, args=(connector_id, run_id), daemon=True).start()
    return run_id


def execute_sync(connector_id: str, run_id: str) -> None:
    """Read everything first, then save it in one transaction so a failed sync changes nothing."""
    definition = get_definition(connector_id)
    conn = get_conn()
    try:
        try:
            row = _load(conn, connector_id)
            result = definition.fetch(_target(definition, row))
            conn.execute("BEGIN IMMEDIATE")
            counts = _save_records(conn, connector_id, result.records)
            evidence_id = _save_evidence(conn, definition, row, result.records)
            message = " ".join([
                f"Read {counts['read']} records: {counts['created']} new, {counts['updated']} changed, {counts['removed']} no longer found.",
                *([f"Saved evidence {evidence_id}."] if evidence_id else []),
                *(f"{note}." for note in result.notes),
            ])
            _finish_run(conn, run_id, "success", message, counts)
            append_audit_log(
                conn, SYSTEM_ACTOR["name"], SYSTEM_ACTOR["role"], "CONNECTOR_SYNCED", "connector", connector_id, None,
                {"run_id": run_id, **counts, "evidence_id": evidence_id},
            )
            conn.commit()
            _log(logging.INFO, connector_id, message)
        except Exception as err:
            conn.rollback()
            if isinstance(err, ConnectorError):
                message = str(err)
                _log(logging.ERROR, connector_id, f"sync failed. {message}")
            else:
                logger.exception("Unexpected error syncing %s", connector_id, extra={"category": "connector"})
                message = "The sync stopped because of an unexpected error. Details are on the Logs page."
            _finish_run(conn, run_id, "failed", message)
            conn.commit()
    finally:
        conn.close()


def _save_records(conn: sqlite3.Connection, connector_id: str, records: list[SourceRecord]) -> dict[str, int]:
    now = utc_now_iso()
    counts = {"read": len(records), "created": 0, "updated": 0, "removed": 0}
    known = {
        (r["record_type"], r["external_id"]): dict(r)
        for r in conn.execute("SELECT * FROM connector_records WHERE connector_id = ?", (connector_id,)).fetchall()
    }
    seen: set[tuple[str, str]] = set()
    for rec in records:
        key = (rec.record_type, rec.external_id)
        if key in seen:
            continue
        seen.add(key)
        old = known.get(key)
        payload = json.dumps(rec.data, sort_keys=True)
        values = (rec.title, rec.status, rec.owner, rec.url, rec.updated_at, payload)
        changed = old is None or not old["present"] or values != tuple(
            old[c] for c in ("title", "status", "owner", "url", "source_updated_at", "payload_json")
        )
        if not changed:
            conn.execute(
                "UPDATE connector_records SET last_seen_at = ? WHERE connector_id = ? AND record_type = ? AND external_id = ?",
                (now, connector_id, *key),
            )
            continue
        counts["created" if old is None else "updated"] += 1
        linked_type, linked_id = _link_to_grc(conn, connector_id, rec, old, now)
        conn.execute(
            """INSERT INTO connector_records (connector_id, record_type, external_id, title, status, owner, url,
                   source_updated_at, payload_json, linked_type, linked_id, present, first_seen_at, last_seen_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
               ON CONFLICT(connector_id, record_type, external_id) DO UPDATE SET
                   title = excluded.title, status = excluded.status, owner = excluded.owner, url = excluded.url,
                   source_updated_at = excluded.source_updated_at, payload_json = excluded.payload_json,
                   linked_type = excluded.linked_type, linked_id = excluded.linked_id, present = 1,
                   last_seen_at = excluded.last_seen_at""",
            (connector_id, *key, *values, linked_type, linked_id, now, now),
        )
    for key, old in known.items():
        if key not in seen and old["present"]:
            counts["removed"] += 1
            conn.execute(
                "UPDATE connector_records SET present = 0 WHERE connector_id = ? AND record_type = ? AND external_id = ?",
                (connector_id, *key),
            )
    return counts


def _link_to_grc(
    conn: sqlite3.Connection, connector_id: str, rec: SourceRecord, old: dict[str, Any] | None, now: str
) -> tuple[str, str]:
    if connector_id == "databricks":
        return "asset", _save_asset(conn, rec, old, now)
    if connector_id == "jira":
        return "issue", _save_issue(conn, rec, old, now)
    return "", ""


def _save_asset(conn: sqlite3.Connection, rec: SourceRecord, old: dict[str, Any] | None, now: str) -> str:
    """Add or refresh an asset. Values a person may have set here are never overwritten."""
    urn = f"urn:databricks:table:{rec.external_id}"
    asset = conn.execute("SELECT id, owner FROM assets WHERE urn = ?", (urn,)).fetchone()
    asset_type = f"Databricks {rec.data['table_type'].replace('_', ' ').title()}".strip()
    owner = rec.owner or "Unassigned"
    if asset:
        # Follow the owner in Databricks only while nobody has chosen a different one here.
        previous = (old["owner"] or "Unassigned") if old else None
        conn.execute(
            "UPDATE assets SET name = ?, asset_type = ?, owner = ? WHERE id = ?",
            (rec.title, asset_type, owner if asset["owner"] == previous else asset["owner"], asset["id"]),
        )
        return asset["id"]
    asset_id = new_id("AST", 8)
    schema = rec.data["schema"]
    zone = next((zone for word, zone in _ZONES.items() if word in schema.lower()), "not set")
    conn.execute(
        """INSERT INTO assets (id, urn, name, asset_type, platform_area, domain, owner, steward, classification_tags,
               purpose_tags, retention_days, residency, zone, registered, abac_protected, dq_score, source, created_at)
           VALUES (?, ?, ?, ?, 'A01', ?, ?, 'Unassigned', 'Unclassified', 'none', 0, 'Not set', ?, 1, 0, NULL, 'databricks', ?)""",
        (asset_id, urn, rec.title, asset_type, f"{rec.data['catalog']}.{schema}", owner, zone, now),
    )
    return asset_id


def _save_issue(conn: sqlite3.Connection, rec: SourceRecord, old: dict[str, Any] | None, now: str) -> str:
    labels = [str(label).upper() for label in rec.data["labels"]]
    area = next((label for label in labels if re.fullmatch(r"A(0[1-9]|10)", label)), "")
    control = next(
        (c for label in labels if (c := conn.execute(
            "SELECT id, platform_area FROM controls WHERE UPPER(id) = ?", (label,)).fetchone())), None,
    )
    control_id = control["id"] if control else None
    area = area or (control["platform_area"] if control else "Not set")
    severity = _JIRA_SEVERITY.get(rec.data["priority"].lower(), "medium")
    status = _JIRA_STATUS.get(rec.data["status_category"], "open")
    owner = rec.owner or "Unassigned"
    due = rec.data["due_date"]

    issue_id = old["linked_id"] if old else ""
    issue = conn.execute("SELECT status FROM issues WHERE id = ?", (issue_id,)).fetchone() if issue_id else None
    if issue:
        # Only a status change in Jira moves the status here, so a retest and closure is not undone by the next sync.
        jira_moved = json.loads(old["payload_json"])["status_category"] != rec.data["status_category"]
        new_status = status if jira_moved else issue["status"]
        conn.execute(
            """UPDATE issues SET title = ?, control_id = ?, platform_area = ?, severity = ?, owner = ?, due_date = ?,
               retest_passed = CASE WHEN ? THEN 0 ELSE retest_passed END, status = ?, updated_at = ? WHERE id = ?""",
            (rec.title, control_id, area, severity, owner, due, jira_moved, new_status, now, issue_id),
        )
        return issue_id
    issue_id = new_id("ISS", 8)
    conn.execute(
        """INSERT INTO issues (id, title, source, control_id, platform_area, severity, owner, due_date, action_plan,
           status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (issue_id, rec.title, f"Jira {rec.external_id}", control_id, area, severity, owner, due,
         f"Tracked in Jira: {rec.url}", status, now, now),
    )
    return issue_id


def _save_evidence(
    conn: sqlite3.Connection, definition: ConnectorDefinition, row: dict[str, Any], records: list[SourceRecord]
) -> str | None:
    """Keep a hashed snapshot for the chosen control, but only when something has changed."""
    control_id = row["control_id"]
    if not control_id or not conn.execute("SELECT 1 FROM controls WHERE id = ?", (control_id,)).fetchone():
        return None
    payload = json.dumps(
        {
            "system": definition.name, "address": row["base_url"], "scope": row["settings"],
            "records": sorted(([r.record_type, r.external_id, r.title, r.status, r.owner] for r in records)),
        },
        sort_keys=True,
    )
    digest = sha256_hex(payload)
    if digest == row["last_evidence_hash"]:
        return None
    today = datetime.now(timezone.utc)
    obligations = conn.execute(
        "SELECT obligation_id FROM control_obligation_map WHERE control_id = ? ORDER BY obligation_id", (control_id,)
    ).fetchall()
    evidence_id, _ = create_evidence_record(
        conn, title=f"{definition.name} snapshot: {len(records)} records", control_id=control_id,
        obligation_ids=", ".join(o["obligation_id"] for o in obligations), period=f"{today.year}-Q{(today.month - 1) // 3 + 1}",
        asset_refs="", evidence_type="Connector Snapshot", payload_content=payload, collector=f"{definition.name} connector",
    )
    conn.execute("UPDATE connectors SET last_evidence_hash = ? WHERE id = ?", (digest, definition.id))
    return evidence_id


def run_due_syncs() -> None:
    """Run each scheduled connector whose last sync is older than its interval."""
    conn = get_conn()
    due: list[tuple[str, str]] = []
    try:
        for definition in CONNECTORS.values():
            row = _load(conn, definition.id)
            if not row["schedule_minutes"]:
                continue
            try:
                _target(definition, row)
            except ConnectorError:
                continue  # Not set up yet; the Connectors page already says what is missing.
            last = conn.execute(
                "SELECT MAX(started_at) AS t FROM connector_runs WHERE connector_id = ? AND run_type = 'sync'", (definition.id,)
            ).fetchone()["t"]
            if last and last > _iso_minutes_ago(row["schedule_minutes"]):
                continue
            try:
                due.append((definition.id, _start_run(conn, definition.id, "sync", "schedule", SYSTEM_ACTOR)))
            except ConflictError:
                continue
    finally:
        conn.close()
    for connector_id, run_id in due:
        execute_sync(connector_id, run_id)
