"""Audit reports: one for the Risk Council and executives, one for technology leaders.

A draft is built from the current records. Issuing one stores a frozen copy with its hash.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.core.crypto import new_id, sha256_hex, utc_now_iso, utc_offset_iso, utc_today_str
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.services.audit_service import FINISHED, build_heatmap, list_findings, load_engagement
from app.services.workspace_service import get_workspace

REPORTS = {
    "executive": {"title": "Audit Report for the Risk Council and Executives", "audience": "Risk Council and Executives"},
    "technology": {"title": "Audit Report for Technology Leadership", "audience": "CTO, CIO, TPM, TDM and Technology Leads"},
}
GATE_DAYS = 30


def _check_kind(kind: str) -> None:
    if kind not in REPORTS:
        raise NotFoundError(f"Report '{kind}' not found")


def _counts(conn: sqlite3.Connection, findings: list[dict[str, Any]]) -> dict[str, int]:
    def count(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

    return {
        "findings": len(findings),
        "open_findings": sum(f["status"] not in FINISHED for f in findings),
        "overdue_actions": sum(f["overdue"] for f in findings),
        "controls": count("SELECT COUNT(*) FROM controls WHERE status != 'retired'"),
        "effective_controls": count("SELECT COUNT(*) FROM controls WHERE status != 'retired' AND effectiveness = 'effective'"),
        "risks": count("SELECT COUNT(*) FROM risks_kris WHERE status = 'open'"),
        "risks_above_appetite": count("SELECT COUNT(*) FROM risks_kris WHERE status = 'open' AND residual_score > appetite_threshold"),
    }


def _executive_sections(conn: sqlite3.Connection, findings: list[dict[str, Any]]) -> dict[str, Any]:
    decisions = [
        {"id": e["id"], "text": "Approve or reject an exception", "detail": e["scope"]}
        for e in conn.execute("SELECT id, scope FROM exceptions WHERE status = 'pending' AND required_approver_role = 'executive' ORDER BY id")
    ]
    decisions += [
        {"id": f["id"], "text": "Agree an action, owner and due date", "detail": f["title"]} for f in findings if f["status"] == "awaiting_response"
    ]
    decisions += [
        {"id": f["id"], "text": f"Resolve an action that was due on {f['due_date']}", "detail": f["title"]} for f in findings if f["overdue"]
    ]
    return {
        "decisions": decisions,
        "risks": rows_to_list(conn.execute(
            """SELECT id, title, platform_area, owner, residual_score, appetite_threshold, treatment, preplanned_action FROM risks_kris
               WHERE status = 'open' AND residual_score > appetite_threshold ORDER BY residual_score - appetite_threshold DESC, id"""
        ).fetchall()),
        "breaches": rows_to_list(conn.execute(
            """SELECT id, title, owner, authority_deadline, authority_notified_at FROM incidents
               WHERE personal_data_breach = 1 AND status != 'closed' ORDER BY authority_deadline"""
        ).fetchall()),
    }


def _technology_sections(conn: sqlite3.Connection) -> dict[str, Any]:
    today = utc_today_str()
    controls = rows_to_list(conn.execute(
        """SELECT c.id, c.title, c.platform_area, c.owner, c.effectiveness, t.summary AS test_summary, t.tested_at
           FROM controls c LEFT JOIN control_tests t ON t.id =
               (SELECT id FROM control_tests WHERE control_id = c.id ORDER BY tested_at DESC, id DESC LIMIT 1)
           WHERE c.status != 'retired' AND c.effectiveness != 'effective'
           ORDER BY c.effectiveness != 'deficient', c.effectiveness = 'not_tested', c.platform_area, c.id"""
    ).fetchall())
    issues = rows_to_list(conn.execute(
        """SELECT id, title, platform_area, severity, owner, due_date, action_plan, status FROM issues WHERE status != 'closed'
           ORDER BY CASE severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, due_date"""
    ).fetchall())
    for issue in issues:
        issue["overdue"] = issue["due_date"] < today
    return {
        "controls": controls,
        "issues": issues,
        "measures": rows_to_list(conn.execute(
            """SELECT id, name, platform_area, owner, current_value, interim_target, unit, target_direction, status FROM measures
               WHERE status != 'on_target' ORDER BY status != 'breach', platform_area"""
        ).fetchall()),
        "evidence": rows_to_list(conn.execute(
            """SELECT e.id, e.title, e.control_id, e.collected_at, e.status, c.owner FROM evidence e JOIN controls c ON c.id = e.control_id
               WHERE e.status IN ('stale', 'tampered') ORDER BY e.collected_at"""
        ).fetchall()),
        "gate_days": GATE_DAYS,
        "gates": rows_to_list(conn.execute(
            """SELECT p.id, p.name, COUNT(*) AS stopped, MAX(g.timestamp) AS latest FROM gate_decisions g JOIN policies p ON p.id = g.policy_id
               WHERE g.outcome IN ('BLOCK', 'QUARANTINE') AND g.is_dry_run = 0 AND g.timestamp >= ? GROUP BY p.id ORDER BY stopped DESC, p.id""",
            (utc_offset_iso(days=-GATE_DAYS),),
        ).fetchall()),
    }


def build_report(conn: sqlite3.Connection, kind: str, engagement_id: str) -> dict[str, Any]:
    _check_kind(kind)
    engagement = load_engagement(conn, engagement_id)
    findings = list_findings(conn, engagement["title"])
    heatmap = build_heatmap(conn)
    for area in heatmap["areas"]:
        for cell in area["cells"].values():
            del cell["items"]  # The report shows the colours; the Heatmap page lists the records.
    return {
        "kind": kind,
        **REPORTS[kind],
        "sample_data": get_workspace(conn)["sample_data"],
        "as_of": utc_now_iso(),
        "engagement": {f: engagement[f] for f in ("id", "title", "scope", "lead_auditor", "starts_on", "ends_on", "stage")},
        "counts": _counts(conn, findings),
        "findings": findings,
        "heatmap": heatmap,
        **(_executive_sections(conn, findings) if kind == "executive" else _technology_sections(conn)),
    }


def issue_report(conn: sqlite3.Connection, persona: dict[str, Any], kind: str, body: dict[str, Any]) -> str:
    _check_kind(kind)
    conn.execute("BEGIN IMMEDIATE")
    engagement = load_engagement(conn, (body.get("engagement_id") or "").strip())
    if engagement["stage"] not in ("reporting", "follow_up"):
        raise ConflictError("Reports can be issued while an audit is in the Report or Follow-up stage")
    opinion, summary = (body.get("opinion") or "").strip(), (body.get("summary") or "").strip()
    if not opinion:
        raise ValidationError("Choose an overall opinion")
    if not summary:
        raise ValidationError("Summary is required")
    content = {**build_report(conn, kind, engagement["id"]), "opinion": opinion, "summary": summary}
    content_json = json.dumps(content, sort_keys=True)
    report_id, digest = new_id("RPT"), sha256_hex(content_json)
    conn.execute(
        """INSERT INTO audit_reports (id, engagement_id, kind, opinion, content_json, sha256, issued_by, issued_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (report_id, engagement["id"], kind, opinion, content_json, digest, persona["name"], content["as_of"]),
    )
    append_audit_log(
        conn, persona["name"], persona["role"], "AUDIT_REPORT_ISSUED", "audit_report", report_id, None,
        {"kind": kind, "engagement": engagement["id"], "opinion": opinion, "sha256": digest},
    )
    conn.commit()
    return report_id


def read_issued_report(conn: sqlite3.Connection, report_id: str) -> dict[str, Any]:
    row = row_to_dict(conn.execute("SELECT * FROM audit_reports WHERE id = ?", (report_id,)).fetchone())
    if not row:
        raise NotFoundError(f"Report '{report_id}' not found")
    return {
        **json.loads(row["content_json"]),
        "issued": {f: row[f] for f in ("id", "issued_by", "issued_at", "sha256")},
        "unchanged": sha256_hex(row["content_json"]) == row["sha256"],
    }
