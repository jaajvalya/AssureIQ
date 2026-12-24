"""Audits: their stages, findings, management's actions and the heatmap by EDP area."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.core.crypto import new_id, utc_now_iso, utc_today_str
from app.core.errors import ConflictError, NotFoundError, SegregationOfDutiesError, ValidationError
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list

# (key, name, who does the work, what happens)
STAGES = (
    ("planning", "Plan", "Internal Audit", "Agree the scope, dates and lead auditor."),
    ("fieldwork", "Fieldwork", "Internal Audit", "Test controls, check evidence and record findings."),
    ("findings", "Agree actions", "Management", "Give each finding an action, an owner and a due date."),
    ("reporting", "Report", "Internal Audit", "Issue the executive report and the technology report."),
    ("follow_up", "Follow-up", "Management, then Internal Audit", "Finish each action. Internal Audit checks it and closes the finding."),
    ("closed", "Closed", "Internal Audit", "Everything has been checked. The audit can no longer change."),
)
STAGE_KEYS = tuple(s[0] for s in STAGES)
REPORT_NAMES = {"executive": "executive report", "technology": "technology report"}
FINISHED = ("no_action", "closed")


def _text(body: dict[str, Any], field: str, message: str) -> str:
    value = (body.get(field) or "").strip()
    if not value:
        raise ValidationError(message)
    return value


def _log(conn: sqlite3.Connection, persona: dict[str, Any], action: str, kind: str, object_id: str, before: Any, after: Any) -> None:
    append_audit_log(conn, persona["name"], persona["role"], action, kind, object_id, before, after)
    conn.commit()


# --- Findings ---------------------------------------------------------------------------------


def _finding_status(f: dict[str, Any]) -> str:
    if f["closed_at"]:
        return "closed"
    if f["rating"] == "satisfactory":
        return "no_action"
    if not f["action_plan"]:
        return "awaiting_response"
    return "ready_to_check" if f["completed_at"] else "in_progress"


def list_findings(conn: sqlite3.Connection, engagement: str | None = None) -> list[dict[str, Any]]:
    """Findings with the agreed action, the control's EDP area and a status worked out from both."""
    today = utc_today_str()
    findings = rows_to_list(conn.execute(
        """SELECT f.*, c.title AS control_title, c.platform_area, c.owner AS control_owner,
                  r.action_plan, r.owner AS action_owner, r.due_date, r.responded_by, r.responded_at,
                  r.completion_note, r.completed_by, r.completed_at
           FROM auditor_findings f
           LEFT JOIN controls c ON c.id = f.control_id
           LEFT JOIN audit_finding_responses r ON r.finding_id = f.id
           WHERE ? IS NULL OR f.engagement = ?
           ORDER BY f.recorded_at DESC, f.id""",
        (engagement, engagement),
    ).fetchall())
    for f in findings:
        f["status"] = _finding_status(f)
        f["overdue"] = f["status"] == "in_progress" and f["due_date"] < today
    return findings


def _load_finding(conn: sqlite3.Connection, finding_id: str) -> dict[str, Any]:
    finding = next((f for f in list_findings(conn) if f["id"] == finding_id), None)
    if not finding:
        raise NotFoundError(f"Finding '{finding_id}' not found")
    return finding


def _audit_for_new_finding(conn: sqlite3.Connection, title: str) -> str:
    """The named audit, or the only one that is under way when none is named."""
    open_audits = [r["title"] for r in conn.execute("SELECT title FROM audit_engagements WHERE stage NOT IN ('planning', 'closed')")]
    if title in open_audits:
        return title
    if not title and len(open_audits) == 1:
        return open_audits[0]
    raise ValidationError("Choose an audit that has started and is not closed")


def create_finding(conn: sqlite3.Connection, persona: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    conn.execute("BEGIN IMMEDIATE")
    title = _text(body, "title", "Finding title is required")
    detail = _text(body, "finding_detail", "Describe what you found")
    control_id = _text(body, "control_id", "Choose the control you tested")
    rating = _text(body, "rating", "Choose a rating")
    engagement = _audit_for_new_finding(conn, (body.get("engagement") or "").strip())
    finding_id = new_id("AUD-F")
    conn.execute(
        """INSERT INTO auditor_findings (id, engagement, control_id, title, rating, workpaper_ref,
           finding_detail, recommendation, auditor, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (finding_id, engagement, control_id, title, rating, (body.get("workpaper_ref") or "").strip(), detail,
         (body.get("recommendation") or "").strip(), persona["name"], utc_now_iso()),
    )
    _log(conn, persona, "AUDITOR_FINDING_RECORDED", "auditor_finding", finding_id, None, {"control_id": control_id, "rating": rating})
    return _load_finding(conn, finding_id)


def respond_to_finding(conn: sqlite3.Connection, persona: dict[str, Any], finding_id: str, body: dict[str, Any]) -> None:
    """Management agrees, or changes, the action for a finding."""
    conn.execute("BEGIN IMMEDIATE")
    before = _load_finding(conn, finding_id)
    if before["status"] not in ("awaiting_response", "in_progress"):
        raise ConflictError("The action for this finding can no longer be changed")
    after = {
        "action_plan": _text(body, "action_plan", "Describe the action"),
        "owner": _text(body, "owner", "Owner is required"),
        "due_date": _text(body, "due_date", "Due date is required")[:10],
    }
    if after["due_date"] != before["due_date"] and after["due_date"] < utc_today_str():
        raise ValidationError("Due date cannot be in the past")
    conn.execute(
        """INSERT INTO audit_finding_responses (finding_id, action_plan, owner, due_date, responded_by, responded_at)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(finding_id) DO UPDATE SET action_plan = excluded.action_plan, owner = excluded.owner,
               due_date = excluded.due_date, responded_by = excluded.responded_by, responded_at = excluded.responded_at""",
        (finding_id, *after.values(), persona["name"], utc_now_iso()),
    )
    old = {"action_plan": before["action_plan"], "owner": before["action_owner"], "due_date": before["due_date"]}
    _log(conn, persona, "FINDING_ACTION_AGREED", "auditor_finding", finding_id, old if before["action_plan"] else None, after)


def complete_action(conn: sqlite3.Connection, persona: dict[str, Any], finding_id: str, body: dict[str, Any]) -> None:
    conn.execute("BEGIN IMMEDIATE")
    if _load_finding(conn, finding_id)["status"] != "in_progress":
        raise ConflictError("Only an agreed action that is still open can be marked as done")
    note = _text(body, "note", "Describe what was done")
    conn.execute(
        "UPDATE audit_finding_responses SET completion_note = ?, completed_by = ?, completed_at = ? WHERE finding_id = ?",
        (note, persona["name"], utc_now_iso(), finding_id),
    )
    _log(conn, persona, "FINDING_ACTION_DONE", "auditor_finding", finding_id, None, {"note": note})


def check_action(conn: sqlite3.Connection, persona: dict[str, Any], finding_id: str, body: dict[str, Any]) -> None:
    """Internal Audit confirms the action worked and closes the finding, or sends it back."""
    conn.execute("BEGIN IMMEDIATE")
    finding = _load_finding(conn, finding_id)
    if finding["status"] != "ready_to_check":
        raise ConflictError("Management has not marked this action as done")
    if persona["name"] in (finding["responded_by"], finding["completed_by"], finding["action_owner"]):
        raise SegregationOfDutiesError("Someone who worked on this action cannot check it")
    outcome = _text(body, "outcome", "Choose an outcome")
    if outcome not in ("close", "return"):
        raise ValidationError("outcome must be one of: close, return")
    note = _text(body, "note", "Describe what you checked")
    closing = outcome == "close"
    conn.execute(
        "UPDATE auditor_findings SET check_note = ?, checked_by = ?, closed_at = ? WHERE id = ?",
        (note, persona["name"], utc_now_iso() if closing else None, finding_id),
    )
    if not closing:
        conn.execute("UPDATE audit_finding_responses SET completed_by = NULL, completed_at = NULL WHERE finding_id = ?", (finding_id,))
    _log(conn, persona, "FINDING_CLOSED" if closing else "FINDING_RETURNED", "auditor_finding", finding_id, None, {"note": note})


# --- Audits and their stages --------------------------------------------------------------------


def _missing(stage: str, findings: list[dict[str, Any]], issued: dict[str, str]) -> list[str]:
    """What must still happen before the audit may leave this stage, including anything from earlier stages."""
    reached = STAGE_KEYS.index(stage)
    missing = []
    if reached >= 1 and not findings:
        missing.append("Record at least one finding. A satisfactory result counts.")
    if reached >= 2:
        waiting = [f["id"] for f in findings if f["status"] == "awaiting_response"]
        if waiting:
            missing.append(f"Management must agree an action for {', '.join(waiting)}.")
    if reached >= 3:
        latest = max((f["recorded_at"] for f in findings), default="")
        for kind, name in REPORT_NAMES.items():
            if kind not in issued:
                missing.append(f"Issue the {name}.")
            elif issued[kind] < latest:
                missing.append(f"Issue the {name} again. A finding was added after it.")
    if reached >= 4:
        unfinished = [f["id"] for f in findings if f["status"] not in FINISHED]
        if unfinished:
            missing.append(f"Close {', '.join(unfinished)}.")
    return missing


def list_engagements(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    findings = list_findings(conn)
    reports = list_reports(conn)
    engagements = rows_to_list(conn.execute("SELECT * FROM audit_engagements ORDER BY stage = 'closed', COALESCE(starts_on, created_at), id").fetchall())
    for e in engagements:
        own = [f for f in findings if f["engagement"] == e["title"]]
        # Reports are newest first, so the first one of each kind is the latest.
        issued: dict[str, str] = {}
        for r in reports:
            if r["engagement_id"] == e["id"]:
                issued.setdefault(r["kind"], r["issued_at"])
        e["findings"] = len(own)
        e["open_findings"] = sum(f["status"] not in FINISHED for f in own)
        e["missing"] = [] if e["stage"] == "closed" else _missing(e["stage"], own, issued)
    return engagements


def list_reports(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return rows_to_list(conn.execute(
        """SELECT r.id, r.engagement_id, r.kind, r.opinion, r.issued_by, r.issued_at, e.title AS engagement
           FROM audit_reports r JOIN audit_engagements e ON e.id = r.engagement_id ORDER BY r.issued_at DESC, r.rowid DESC"""
    ).fetchall())


def load_engagement(conn: sqlite3.Connection, engagement_id: str) -> dict[str, Any]:
    engagement = row_to_dict(conn.execute("SELECT * FROM audit_engagements WHERE id = ?", (engagement_id,)).fetchone())
    if not engagement:
        raise NotFoundError(f"Audit '{engagement_id}' not found")
    return engagement


def _plan(body: dict[str, Any]) -> dict[str, str]:
    plan = {
        "scope": _text(body, "scope", "Scope is required"),
        "lead_auditor": _text(body, "lead_auditor", "Lead auditor is required"),
        "starts_on": _text(body, "starts_on", "Start date is required")[:10],
        "ends_on": _text(body, "ends_on", "End date is required")[:10],
    }
    if plan["ends_on"] < plan["starts_on"]:
        raise ValidationError("The end date cannot be before the start date")
    return plan


def create_engagement(conn: sqlite3.Connection, persona: dict[str, Any], body: dict[str, Any]) -> str:
    title = _text(body, "title", "Audit name is required")
    plan, now, engagement_id = _plan(body), utc_now_iso(), new_id("AUD")
    conn.execute(
        """INSERT INTO audit_engagements (id, title, scope, lead_auditor, starts_on, ends_on, stage_changed_at, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (engagement_id, title, *plan.values(), now, now),
    )
    _log(conn, persona, "AUDIT_PLANNED", "audit", engagement_id, None, {"title": title, **plan})
    return engagement_id


def update_engagement(conn: sqlite3.Connection, persona: dict[str, Any], engagement_id: str, body: dict[str, Any]) -> None:
    conn.execute("BEGIN IMMEDIATE")
    before = load_engagement(conn, engagement_id)
    if before["stage"] == "closed":
        raise ConflictError("This audit is closed")
    plan = _plan(body)
    conn.execute(
        "UPDATE audit_engagements SET scope = ?, lead_auditor = ?, starts_on = ?, ends_on = ? WHERE id = ?",
        (*plan.values(), engagement_id),
    )
    _log(conn, persona, "AUDIT_CHANGED", "audit", engagement_id, {f: before[f] for f in plan}, plan)


def advance_engagement(conn: sqlite3.Connection, persona: dict[str, Any], engagement_id: str) -> str:
    conn.execute("BEGIN IMMEDIATE")
    load_engagement(conn, engagement_id)
    engagement = next(e for e in list_engagements(conn) if e["id"] == engagement_id)
    if engagement["stage"] == "closed":
        raise ConflictError("This audit is closed")
    if engagement["missing"]:
        raise ConflictError(" ".join(engagement["missing"]))
    stage = STAGE_KEYS[STAGE_KEYS.index(engagement["stage"]) + 1]
    conn.execute("UPDATE audit_engagements SET stage = ?, stage_changed_at = ? WHERE id = ?", (stage, utc_now_iso(), engagement_id))
    _log(conn, persona, "AUDIT_STAGE_CHANGED", "audit", engagement_id, {"stage": engagement["stage"]}, {"stage": stage})
    return stage


# --- Heatmap ------------------------------------------------------------------------------------

# (key, name, what makes a cell red, what makes it amber)
HEATMAP_COLUMNS = (
    ("controls", "Controls", "A control is deficient", "A control is partly effective or not tested"),
    ("findings", "Audit findings", "An open finding is unsatisfactory or its action is overdue", "Another finding is open"),
    ("issues", "Issues", "An open issue is critical or overdue", "Another issue is open"),
    ("evidence", "Evidence", "Evidence has been altered", "Evidence is out of date"),
    ("risks", "Risks", "An open risk is above appetite or its indicator is red", "An indicator is amber"),
    ("measures", "Measures", "A measure is in breach", "A measure is close to its limit"),
)


def _heat_records(conn: sqlite3.Connection) -> list[tuple[str, str, str, dict[str, str]]]:
    """Every record behind the heatmap as (area, column, tone, record)."""
    today = utc_today_str()
    records: list[tuple[str, str, str, dict[str, str]]] = []

    def add(area: str | None, column: str, tone: str, row: Any, detail: str) -> None:
        records.append((area or "", column, tone, {"id": row["id"], "title": row["title"], "tone": tone, "detail": detail}))

    for c in conn.execute("SELECT id, title, platform_area, effectiveness FROM controls WHERE status != 'retired'"):
        tone = {"effective": "green", "deficient": "red"}.get(c["effectiveness"], "amber")
        add(c["platform_area"], "controls", tone, c, c["effectiveness"])
    for f in list_findings(conn):
        bad = f["rating"] == "unsatisfactory" or f["overdue"]
        add(f["platform_area"], "findings", "green" if f["status"] in FINISHED else "red" if bad else "amber", f, f["status"])
    for i in conn.execute("SELECT id, title, platform_area, severity, status, due_date FROM issues"):
        bad = i["severity"] == "critical" or i["due_date"] < today
        add(i["platform_area"], "issues", "green" if i["status"] == "closed" else "red" if bad else "amber", i, i["status"])
    for e in conn.execute("SELECT e.id, e.title, e.status, c.platform_area FROM evidence e JOIN controls c ON c.id = e.control_id WHERE e.status != 'archived'"):
        add(e["platform_area"], "evidence", {"tampered": "red", "stale": "amber"}.get(e["status"], "green"), e, e["status"])
    for r in conn.execute("SELECT id, title, platform_area, residual_score, appetite_threshold, kri_status FROM risks_kris WHERE status = 'open'"):
        bad = r["residual_score"] > r["appetite_threshold"] or r["kri_status"] == "red"
        tone = "red" if bad else "amber" if r["kri_status"] == "yellow" else "green"
        add(r["platform_area"], "risks", tone, r, f"Score {r['residual_score']}, appetite {r['appetite_threshold']}")
    for m in conn.execute("SELECT id, name AS title, platform_area, status, current_value, unit FROM measures"):
        tone = {"breach": "red", "warning": "amber"}.get(m["status"], "green")
        add(m["platform_area"], "measures", tone, m, f"{m['current_value']} {m['unit']}")
    return records


def build_heatmap(conn: sqlite3.Connection) -> dict[str, Any]:
    """Each EDP area against each kind of record. A cell takes the colour of its worst record."""
    names = {r["area_code"]: r["area_name"] for r in conn.execute("SELECT DISTINCT area_code, area_name FROM edp_area_elements")}
    records = _heat_records(conn)
    order = {"red": 0, "amber": 1, "green": 2}
    areas = []
    for code in sorted({*names, *(area for area, *_ in records)}, key=lambda c: (c == "", c)):
        cells = {}
        for key, *_ in HEATMAP_COLUMNS:
            items = sorted((r for area, column, _, r in records if area == code and column == key), key=lambda r: (order[r["tone"]], r["id"]))
            cells[key] = {
                "tone": items[0]["tone"] if items else "none",
                "attention": sum(r["tone"] != "green" for r in items),
                "total": len(items),
                "items": items,
            }
        areas.append({"code": code, "name": names.get(code, "" if code else "No EDP area"), "cells": cells})
    return {
        "columns": [{"key": key, "name": name, "red": red, "amber": amber} for key, name, red, amber in HEATMAP_COLUMNS],
        "areas": areas,
    }
