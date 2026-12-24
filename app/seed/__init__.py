"""Workspace setup: sample data for a new database, or an empty workspace for real records."""

from __future__ import annotations

import sqlite3

from app.core.crypto import utc_offset_iso
from app.db.audit_log import append_audit_log
from app.db.connection import get_conn
from app.db.schema import ALL_TABLES, init_db
from app.seed.admin_seed import ensure_platform_admin, seed_admin_iam
from app.seed.assets_seed import seed_assets_and_edp_areas
from app.seed.config_seed import seed_compliance_config
from app.seed.controls_seed import seed_controls_and_policies, seed_gate_decisions
from app.seed.edp_governance_seed import seed_edp_governance
from app.seed.obligations_seed import seed_obligations
from app.seed.operations_seed import seed_evidence, seed_operations_and_governance
from app.services.connector_service import ensure_connectors
from app.services.workspace_service import get_workspace, save_workspace

WORKSPACE_NAME = "Rheem"

# Setup that stays when the workspace is emptied.
_SETUP_TABLES = frozenset(
    t for t in ALL_TABLES if t.startswith(("auth_", "admin_")) or t == "compliance_framework_config"
)


def _seed_samples(conn: sqlite3.Connection, now: str) -> None:
    seed_obligations(conn, now)
    seed_controls_and_policies(conn, now)
    seed_assets_and_edp_areas(conn)
    seed_evidence(conn)
    seed_gate_decisions(conn)
    seed_operations_and_governance(conn, now)
    seed_edp_governance(conn, now)


def _clear(conn: sqlite3.Connection, tables: list[str]) -> None:
    for table in tables:
        conn.execute(f"DELETE FROM {table}")
    # The evidence and records are gone, so the next sync must save them again.
    conn.execute("UPDATE connectors SET last_evidence_hash = ''")
    # Row numbers of policy decisions start again, so the copy to MongoDB must too.
    conn.execute("DELETE FROM log_export_positions WHERE stream = 'gate_decisions'")


def _ensure_setup(conn: sqlite3.Connection, now: str) -> None:
    """Roles, framework settings, the admin account and connector rows, added only where missing."""
    seed_compliance_config(conn, now)
    seed_admin_iam(conn, now)
    ensure_platform_admin(conn, now)
    ensure_connectors(conn, now)


def seed_database(force: bool = False) -> bool:
    """Prepare the database. Samples are added only to a new database, or when force is set.

    Returns True if sample data was loaded.
    """
    init_db()
    conn = get_conn()
    try:
        now = utc_offset_iso(0)
        workspace = get_workspace(conn)
        has_records = conn.execute("SELECT 1 FROM obligations LIMIT 1").fetchone() is not None
        if not force and (workspace["initialized"] or has_records):
            _ensure_setup(conn, now)
            if not workspace["initialized"]:
                seed_edp_governance(conn, now)  # Older databases may predate the governance records.
                save_workspace(conn, WORKSPACE_NAME, sample_data=True)
            conn.commit()
            return False

        # Reseeding resets demo data but must not lock everyone out, so passwords are kept.
        credentials = conn.execute("SELECT * FROM auth_credentials").fetchall()
        if force:
            _clear(conn, list(ALL_TABLES))
        _seed_samples(conn, now)
        _ensure_setup(conn, now)
        for cred in credentials:
            conn.execute(
                """INSERT OR IGNORE INTO auth_credentials (user_id, password_hash, must_change_password, password_changed_at)
                   SELECT id, ?, ?, ? FROM admin_users WHERE id = ?""",
                (cred["password_hash"], cred["must_change_password"], cred["password_changed_at"], cred["user_id"]),
            )
        save_workspace(conn, WORKSPACE_NAME, sample_data=True)
        conn.commit()
        return True
    finally:
        conn.close()


def empty_workspace() -> None:
    """Delete all GRC records, keeping users, roles, framework settings, connectors and logs."""
    init_db()
    conn = get_conn()
    try:
        _clear(conn, [t for t in ALL_TABLES if t not in _SETUP_TABLES])
        _ensure_setup(conn, utc_offset_iso(0))
        save_workspace(conn, WORKSPACE_NAME, sample_data=False)
        append_audit_log(conn, "Server Administrator", "system", "WORKSPACE_EMPTIED", "workspace", WORKSPACE_NAME, None, None)
        conn.commit()
    finally:
        conn.close()
