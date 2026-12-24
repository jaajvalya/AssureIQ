"""GRC Overview: the governance, compliance and audit records that the dashboard payload does not hold."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.core.crypto import utc_today_str
from app.db.connection import rows_to_list
from app.services.audit_service import STAGES, build_heatmap, list_engagements, list_findings

# Worst first. An obligation takes the state of its weakest control.
READINESS = ("gap", "at_risk", "watch", "on_track")


def _readiness(effectiveness: set[str]) -> str:
    if not effectiveness:
        return "gap"
    if "deficient" in effectiveness:
        return "at_risk"
    return "on_track" if effectiveness == {"effective"} else "watch"


def _obligations(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    tested: dict[str, set[str]] = {}
    for row in conn.execute(
        """SELECT m.obligation_id, c.effectiveness FROM control_obligation_map m
           JOIN controls c ON c.id = m.control_id WHERE c.status != 'retired'"""
    ):
        tested.setdefault(row["obligation_id"], set()).add(row["effectiveness"])
    obligations = rows_to_list(conn.execute(
        "SELECT id, title, obligation_type, owner FROM obligations WHERE status != 'retired'"
    ).fetchall())
    for o in obligations:
        o["readiness"] = _readiness(tested.get(o["id"], set()))
    return sorted(obligations, key=lambda o: (READINESS.index(o["readiness"]), o["obligation_type"] != "regulatory", o["id"]))


def build_overview(conn: sqlite3.Connection) -> dict[str, Any]:
    findings = list_findings(conn)
    return {
        "governance": {
            "domains": rows_to_list(conn.execute(
                """SELECT id, domain_name, data_owner, data_steward, certification_status
                   FROM edp_governance_domains
                   ORDER BY CASE certification_status WHEN 'at_risk' THEN 0 WHEN 'provisional' THEN 1 ELSE 2 END, id"""
            ).fetchall()),
            "meetings": rows_to_list(conn.execute(
                """SELECT id, name, chair, next_session_at FROM edp_governance_councils
                   WHERE status = 'active' AND next_session_at >= ? ORDER BY next_session_at LIMIT 4""",
                (utc_today_str(),),
            ).fetchall()),
            "decisions": rows_to_list(conn.execute(
                """SELECT id, title, status, owner, effective_date FROM edp_governance_decisions
                   ORDER BY status = 'approved', effective_date DESC LIMIT 4"""
            ).fetchall()),
        },
        "compliance": {"obligations": _obligations(conn)},
        "audit": {
            "stages": [{"key": key, "name": name} for key, name, *_ in STAGES],
            "engagements": list_engagements(conn),
            "findings": findings,
            "heatmap": build_heatmap(conn),
        },
    }
