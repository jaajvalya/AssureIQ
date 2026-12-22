"""Modular Enterprise Seed Orchestrator for Pramaan EDP Compliance Platform."""

from __future__ import annotations

from app.core.crypto import utc_offset_iso
from app.db.connection import get_conn
from app.db.schema import ALL_TABLES, init_db
from app.seed.admin_seed import ensure_platform_admin, seed_admin_iam
from app.seed.assets_seed import seed_assets_and_edp_areas
from app.seed.config_seed import seed_compliance_config
from app.seed.controls_seed import seed_controls_and_policies, seed_gate_decisions
from app.seed.edp_governance_seed import seed_edp_governance
from app.seed.obligations_seed import seed_obligations
from app.seed.operations_seed import seed_evidence, seed_operations_and_governance


def seed_database(force: bool = False) -> bool:
    """Initialize schema and populate enterprise seed dataset. Returns True if seeded."""
    init_db()
    conn = get_conn()
    try:
        now = utc_offset_iso(0)
        existing = conn.execute("SELECT COUNT(*) AS c FROM obligations").fetchone()["c"]
        if existing > 0 and not force:
            seed_compliance_config(conn, now)
            seed_admin_iam(conn, now)
            ensure_platform_admin(conn, now)
            seed_edp_governance(conn, now)
            conn.commit()
            return False
        # Reseeding resets demo data but must not lock everyone out, so passwords are kept.
        credentials = conn.execute("SELECT * FROM auth_credentials").fetchall() if force else []
        if force:
            for table in ALL_TABLES:
                conn.execute(f"DELETE FROM {table}")

        seed_obligations(conn, now)
        seed_controls_and_policies(conn, now)
        seed_assets_and_edp_areas(conn)
        seed_evidence(conn)
        seed_gate_decisions(conn)
        seed_operations_and_governance(conn, now)
        seed_compliance_config(conn, now)
        seed_admin_iam(conn, now)
        ensure_platform_admin(conn, now)
        seed_edp_governance(conn, now)
        for cred in credentials:
            conn.execute(
                """INSERT INTO auth_credentials (user_id, password_hash, must_change_password, password_changed_at)
                   SELECT id, ?, ?, ? FROM admin_users WHERE id = ?""",
                (cred["password_hash"], cred["must_change_password"], cred["password_changed_at"], cred["user_id"]),
            )
        conn.commit()
        return True
    finally:
        conn.close()
