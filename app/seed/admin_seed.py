"""Seed Enterprise Admin IAM Entities: Roles, Personas, User Groups, and Users."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.core.crypto import utc_offset_iso

ALL_PERMISSIONS: list[str] = [
    "dashboard:read",
    "obligations:write",
    "controls:write",
    "controls:approve",
    "policies:enforce",
    "evidence:write",
    "exceptions:approve",
    "issues:retest_close",
    "incidents:manage",
    "audit:write_findings",
    "audit:export_pack",
    "config:manage",
    "admin:manage_iam",
]


PLATFORM_ADMIN_USERNAME = "pramaan"


def ensure_platform_admin(conn: sqlite3.Connection, now: str) -> None:
    """Create the platform admin account if it is missing. Its password is set separately, never in code."""
    conn.execute(
        """INSERT OR IGNORE INTO admin_personas (
               id, key, name, title, line_of_defense, default_role_id, accent_color,
               landing_route, description, is_system, status, created_at, updated_at
           ) VALUES ('PER-006', 'platform_admin', 'Platform Administrator', 'Platform Administrator',
                     'Platform Admin', 'ROL-006', '#1E3A8A', 'admin',
                     'Manages users, roles and access for this platform.', 1, 'active', ?, ?)""",
        (now, now),
    )
    conn.execute(
        """INSERT OR IGNORE INTO admin_users (
               id, username, full_name, email, job_title, department, persona_id, role_id,
               mfa_enabled, sso_provider, status, last_login_at, created_at, updated_at
           ) SELECT 'USR-ADMIN', ?, 'Pramaan Administrator', 'pramaan@pramaan.io', 'Platform Administrator',
                    'Platform', id, 'ROL-006', 0, 'Local', 'active', NULL, ?, ?
             FROM admin_personas WHERE key = 'platform_admin'""",
        (PLATFORM_ADMIN_USERNAME, now, now),
    )


def seed_admin_iam(conn: sqlite3.Connection, now: str) -> None:
    """Populate default Three Lines Roles, Personas, User Groups, and Users if empty."""
    existing = conn.execute("SELECT COUNT(*) AS c FROM admin_roles").fetchone()["c"]
    if existing > 0:
        return

    roles: list[tuple[Any, ...]] = [
        (
            "ROL-001", "ROLE-EXEC", "Executive / CDO", "Executive Management",
            "Board-level oversight, high-risk exception acceptance, and executive reporting approval.",
            0, 0, 1, 0, 0,
            json.dumps(["dashboard:read", "obligations:write", "exceptions:approve", "audit:export_pack", "config:manage"]),
            "active", now, now,
        ),
        (
            "ROL-002", "ROLE-COMP", "2nd Line Compliance Officer", "Second Line",
            "Control approval, obligation management, independent issue retest closure, and policy governance.",
            0, 1, 0, 0, 1,
            json.dumps([
                "dashboard:read", "obligations:write", "controls:write", "controls:approve",
                "policies:enforce", "evidence:write", "exceptions:approve", "issues:retest_close",
                "incidents:manage", "audit:export_pack", "config:manage", "admin:manage_iam",
            ]),
            "active", now, now,
        ),
        (
            "ROL-003", "ROLE-OWNER", "1st Line Data Owner", "First Line",
            "Data asset ownership, control operation, evidence collection, and remediation execution.",
            0, 0, 0, 0, 0,
            json.dumps(["dashboard:read", "controls:write", "evidence:write", "policies:enforce"]),
            "active", now, now,
        ),
        (
            "ROL-004", "ROLE-DPO", "Data Protection Officer (DPO)", "Second Line (Privacy)",
            "Statutory privacy oversight, GDPR Art. 30 RoPA, 72h breach notification, and retention governance.",
            0, 1, 0, 0, 0,
            json.dumps([
                "dashboard:read", "obligations:write", "controls:approve", "evidence:write",
                "issues:retest_close", "incidents:manage", "audit:export_pack", "config:manage",
            ]),
            "active", now, now,
        ),
        (
            "ROL-005", "ROLE-AUD", "Internal Auditor (3rd Line)", "Third Line (Independent)",
            "Strict read-only access to management records with isolated independent workpapers and audit pack exports.",
            1, 0, 0, 1, 0,
            json.dumps(["dashboard:read", "audit:write_findings", "audit:export_pack"]),
            "active", now, now,
        ),
        (
            "ROL-006", "ROLE-ADMIN", "Platform IAM Administrator", "Platform Admin",
            "Manages personas, user groups, users, RBAC roles, SSO/MFA policies, and enterprise framework configuration.",
            0, 0, 0, 0, 1,
            json.dumps(["dashboard:read", "config:manage", "admin:manage_iam"]),
            "active", now, now,
        ),
    ]
    conn.executemany(
        """INSERT INTO admin_roles (
               id, code, name, line_of_defense, description,
               readonly_management, can_approve_second_line, can_approve_high_risk_exception,
               can_write_auditor_findings, can_manage_admin, permissions_json,
               status, created_at, updated_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        roles,
    )

    personas: list[tuple[Any, ...]] = [
        (
            "PER-001", "compliance", "2nd Line Compliance", "VP Compliance & Risk (2nd Line)",
            "Second Line", "ROL-002", "#2563EB", "home",
            "Oversees compliance framework, approves controls, retests issues, and monitors KRIs.",
            1, "active", now, now,
        ),
        (
            "PER-002", "executive", "Executive / CDO", "Chief Data Officer (CDO)",
            "Executive Management", "ROL-001", "#1D4ED8", "home",
            "Reviews board posture dashboards, accepts high-risk exceptions, and signs off RPT-01 packs.",
            1, "active", now, now,
        ),
        (
            "PER-003", "owner", "1st Line Data Owner", "Domain Data Owner (1st Line)",
            "First Line", "ROL-003", "#059669", "edp-areas",
            "Operates data assets across A01–A10, resolves DQ/remediation issues, and uploads evidence.",
            1, "active", now, now,
        ),
        (
            "PER-004", "dpo", "DPO (Privacy)", "Data Protection Officer (DPO)",
            "Second Line (Privacy)", "ROL-004", "#0284C7", "risks",
            "Manages GDPR/DPDP obligations, RoPA, retention purges, and 72-hour regulatory breach clocks.",
            1, "active", now, now,
        ),
        (
            "PER-005", "auditor", "Internal Auditor (3rd Line)", "Director of Internal Audit (3rd Line)",
            "Third Line (Independent)", "ROL-005", "#64748B", "assurance",
            "Independent assurance with read-only management visibility, isolated findings, and RPT-15 audit packs.",
            1, "active", now, now,
        ),
    ]
    conn.executemany(
        """INSERT INTO admin_personas (
               id, key, name, title, line_of_defense, default_role_id, accent_color,
               landing_route, description, is_system, status, created_at, updated_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        personas,
    )

    groups: list[tuple[Any, ...]] = [
        (
            "GRP-001", "GRP-2ND-COMP", "2nd Line Compliance & Risk",
            "Enterprise compliance officers responsible for control approvals, obligations, and independent retesting.",
            "Three Lines", "ROL-002", "Marcus Chen", "All Areas (A01–A10)", "active", now, now,
        ),
        (
            "GRP-002", "GRP-1ST-OWNERS", "1st Line Data Owners & Stewards",
            "Domain data owners and technical stewards operating lakehouse pipelines, DQ rules, and catalog assets.",
            "Three Lines", "ROL-003", "Priya Nair", "A01–A06, A08, A10", "active", now, now,
        ),
        (
            "GRP-003", "GRP-DPO-PRIV", "Privacy & DPO Office",
            "Data protection officers managing GDPR/DPDP compliance, RoPA, DPIAs, retention, and 72h breach clocks.",
            "Functional", "ROL-004", "Dr. Henrik Lind", "A07 Metadata & Privacy", "active", now, now,
        ),
        (
            "GRP-004", "GRP-3RD-AUDIT", "Internal Audit (3rd Line)",
            "Independent assurance auditors with strict read-only management separation and workpaper isolation.",
            "Three Lines", "ROL-005", "Sarah Al-Mansoor", "Enterprise-Wide (Read-Only)", "active", now, now,
        ),
        (
            "GRP-005", "GRP-EXEC-BOARD", "Executive Risk & Compliance Committee",
            "Senior leadership reviewing executive dashboards, risk appetite thresholds, and critical waivers.",
            "Governance Committee", "ROL-001", "Elena Vance", "Board & Executive (M12)", "active", now, now,
        ),
        (
            "GRP-006", "GRP-AI-GOV", "AI & GenAI Governance Board",
            "Cross-functional group governing EU AI Act Annex III models, RAG vector stores, and prompt DLP policies.",
            "Governance Committee", "ROL-002", "Marcus Chen", "A09 Context Layer (AI)", "active", now, now,
        ),
    ]
    conn.executemany(
        """INSERT INTO admin_groups (
               id, code, name, description, group_type, default_role_id, owner,
               edp_scope, status, created_at, updated_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        groups,
    )

    users: list[tuple[Any, ...]] = [
        ("USR-001", "evance", "Elena Vance", "elena.vance@pramaan.io", "Chief Data Officer (CDO)", "Executive Office", "PER-002", "ROL-001", 1, "Okta SAML", "active", utc_offset_iso(hours=-1), now, now),
        ("USR-002", "mchen", "Marcus Chen", "marcus.chen@pramaan.io", "VP Compliance & Risk", "Enterprise Compliance", "PER-001", "ROL-002", 1, "Okta SAML", "active", utc_offset_iso(hours=-0.5), now, now),
        ("USR-003", "pnair", "Priya Nair", "priya.nair@pramaan.io", "Domain Data Owner", "Data Platform Engineering", "PER-003", "ROL-003", 1, "Okta SAML", "active", utc_offset_iso(hours=-2), now, now),
        ("USR-004", "hlind", "Dr. Henrik Lind", "henrik.lind@pramaan.io", "Data Protection Officer", "Legal & Privacy", "PER-004", "ROL-004", 1, "Entra ID OIDC", "active", utc_offset_iso(hours=-3), now, now),
        ("USR-005", "salmansoor", "Sarah Al-Mansoor", "sarah.almansoor@pramaan.io", "Director of Internal Audit", "Internal Audit (3rd Line)", "PER-005", "ROL-005", 1, "Entra ID OIDC", "active", utc_offset_iso(hours=-4), now, now),
        ("USR-006", "arao", "Ananya Rao", "ananya.rao@pramaan.io", "Senior Data Steward", "Customer 360 Domain", "PER-003", "ROL-003", 1, "Okta SAML", "active", utc_offset_iso(hours=-6), now, now),
        ("USR-007", "dkim", "David Kim", "david.kim@pramaan.io", "Lead AI Governance Engineer", "AI & GenAI Platform", "PER-003", "ROL-003", 1, "Okta SAML", "active", utc_offset_iso(hours=-5), now, now),
        ("USR-008", "loconnor", "Liam O'Connor", "liam.oconnor@pramaan.io", "Finance Risk Steward", "Finance & Risk Analytics", "PER-003", "ROL-006", 1, "Entra ID OIDC", "active", utc_offset_iso(hours=-12), now, now),
    ]
    conn.executemany(
        """INSERT INTO admin_users (
               id, username, full_name, email, job_title, department,
               persona_id, role_id, mfa_enabled, sso_provider, status,
               last_login_at, created_at, updated_at
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        users,
    )

    memberships: list[tuple[str, str, str, str]] = [
        ("USR-001", "GRP-005", "Marcus Chen", now),
        ("USR-001", "GRP-006", "Marcus Chen", now),
        ("USR-002", "GRP-001", "Marcus Chen", now),
        ("USR-002", "GRP-005", "Marcus Chen", now),
        ("USR-002", "GRP-006", "Marcus Chen", now),
        ("USR-003", "GRP-002", "Marcus Chen", now),
        ("USR-003", "GRP-006", "Marcus Chen", now),
        ("USR-004", "GRP-003", "Marcus Chen", now),
        ("USR-004", "GRP-001", "Marcus Chen", now),
        ("USR-005", "GRP-004", "Marcus Chen", now),
        ("USR-006", "GRP-002", "Marcus Chen", now),
        ("USR-006", "GRP-003", "Marcus Chen", now),
        ("USR-007", "GRP-002", "Marcus Chen", now),
        ("USR-007", "GRP-006", "Marcus Chen", now),
        ("USR-008", "GRP-002", "Marcus Chen", now),
    ]
    conn.executemany(
        "INSERT INTO admin_user_groups (user_id, group_id, added_by, added_at) VALUES (?, ?, ?, ?)",
        memberships,
    )
