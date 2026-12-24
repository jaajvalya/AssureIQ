"""Three Lines Model RBAC personas and Segregation of Duties (SoD) guards (FR-044, FR-048, NFR-18, NFR-19)."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.core.errors import AuthorityMatrixError, ThreeLinesReadOnlyError

PERSONAS: dict[str, dict[str, Any]] = {
    "executive": {
        "role": "executive",
        "name": "Elena Vance",
        "title": "Chief Data Officer (CDO)",
        "line": "Executive Management",
        "readonly_management": False,
        "can_approve_high_risk_exception": True,
        "can_approve_second_line": False,
        "can_write_auditor_findings": False,
    },
    "compliance": {
        "role": "compliance",
        "name": "Marcus Chen",
        "title": "VP Compliance & Risk (2nd Line)",
        "line": "Second Line",
        "readonly_management": False,
        "can_approve_high_risk_exception": False,
        "can_approve_second_line": True,
        "can_write_auditor_findings": False,
    },
    "owner": {
        "role": "owner",
        "name": "Priya Nair",
        "title": "Domain Data Owner (1st Line)",
        "line": "First Line",
        "readonly_management": False,
        "can_approve_high_risk_exception": False,
        "can_approve_second_line": False,
        "can_write_auditor_findings": False,
    },
    "dpo": {
        "role": "dpo",
        "name": "Dr. Henrik Lind",
        "title": "Data Protection Officer (DPO)",
        "line": "Second Line (Privacy)",
        "readonly_management": False,
        "can_approve_high_risk_exception": False,
        "can_approve_second_line": True,
        "can_write_auditor_findings": False,
    },
    "auditor": {
        "role": "auditor",
        "name": "Sarah Al-Mansoor",
        "title": "Director of Internal Audit (3rd Line)",
        "line": "Third Line (Independent)",
        "readonly_management": True,
        "can_approve_high_risk_exception": False,
        "can_approve_second_line": False,
        "can_write_auditor_findings": True,
    },
}


def require_management_write(
    persona: dict[str, Any],
    conn: sqlite3.Connection,
    action: str,
    obj_id: str,
) -> None:
    """Enforce Three Lines Model: 3rd Line Internal Audit has strict read-only access to management data."""
    if persona["readonly_management"]:
        from app.db.audit_log import append_audit_log

        append_audit_log(
            conn,
            persona["name"],
            persona["role"],
            "BLOCKED_READONLY_WRITE",
            "governance",
            obj_id,
            None,
            {"attempted_action": action, "reason": "Three Lines Independence (FR-044)"},
        )
        conn.commit()
        raise ThreeLinesReadOnlyError(
            "Three Lines Independence Violation (FR-044 / NFR-18): Internal Audit (3rd Line) has strict "
            "read-only access to management controls, policies, and evidence. Record independent work in "
            "the Assurance Workspace (M13)."
        )


def require_admin(persona: dict[str, Any]) -> None:
    """Only roles with the 'manage admin' capability may view or change Admin (IAM)."""
    if not persona["can_manage_admin"]:
        raise AuthorityMatrixError("Only administrators can manage users and access", code="ADMIN_ONLY")


def require_admin_write(persona: dict[str, Any], conn: sqlite3.Connection, action: str, obj_id: str) -> None:
    """Guard every Admin (IAM) change and record refused attempts."""
    require_management_write(persona, conn, action, obj_id)
    if not persona["can_manage_admin"]:
        from app.db.audit_log import append_audit_log

        append_audit_log(
            conn, persona["name"], persona["role"], "BLOCKED_ADMIN_WRITE", "admin", obj_id, None,
            {"attempted_action": action},
        )
        conn.commit()
    require_admin(persona)


def require_auditor_role(persona: dict[str, Any]) -> None:
    """Enforce NFR-18 logical separation: only 3rd-Line Internal Audit may write independent findings."""
    if not persona["can_write_auditor_findings"]:
        raise AuthorityMatrixError(
            "Independence Rule (FR-045 / NFR-18): Only Internal Audit (3rd Line) can record independent "
            "auditor findings.",
            code="AUDITOR_ONLY",
        )
