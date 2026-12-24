"""Local account sign-in, server-side sessions & attempt throttling, backed by Admin (IAM) users."""

from __future__ import annotations

import logging
import secrets
import sqlite3
import time
from typing import Any

from app.core.crypto import sha256_hex, utc_now_iso
from app.core.errors import ComplianceError, ValidationError
from app.core.logs import current_user
from app.core.passwords import hash_password, validate_password, verify_password
from app.db.audit_log import append_audit_log

logger = logging.getLogger("pramaan")

SESSION_IDLE_SECONDS = 60 * 60
SESSION_MAX_SECONDS = 12 * 60 * 60
SESSION_TOUCH_SECONDS = 60
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 15 * 60

# A user can sign in only while their account, role and persona are all active.
_PRINCIPAL_SQL = """
    SELECT u.id AS user_id, u.username, u.email, u.full_name, u.job_title,
           p.key AS persona_key, p.name AS persona_name, p.accent_color, p.landing_route,
           r.line_of_defense, r.readonly_management, r.can_approve_second_line,
           r.can_approve_high_risk_exception, r.can_write_auditor_findings, r.can_manage_admin,
           c.must_change_password
    FROM admin_users u
    JOIN admin_roles r ON r.id = u.role_id AND r.status = 'active'
    JOIN admin_personas p ON p.id = u.persona_id AND p.status = 'active'
    JOIN auth_credentials c ON c.user_id = u.id
    WHERE u.status = 'active'
"""


def _now() -> int:
    return int(time.time())


def load_principal(conn: sqlite3.Connection, user_id: str) -> dict[str, Any] | None:
    """Build the acting identity from the user's current Admin (IAM) record, or None if inactive."""
    row = conn.execute(f"{_PRINCIPAL_SQL} AND u.id = ?", (user_id,)).fetchone()
    if row is None:
        return None
    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "email": row["email"],
        "role": row["persona_key"],
        "name": row["full_name"],
        "title": row["job_title"],
        "line": row["line_of_defense"],
        "persona_name": row["persona_name"],
        "accent_color": row["accent_color"],
        "landing_route": row["landing_route"],
        "readonly_management": bool(row["readonly_management"]),
        "can_approve_second_line": bool(row["can_approve_second_line"]),
        "can_approve_high_risk_exception": bool(row["can_approve_high_risk_exception"]),
        "can_write_auditor_findings": bool(row["can_write_auditor_findings"]),
        "can_manage_admin": bool(row["can_manage_admin"]),
        "must_change_password": bool(row["must_change_password"]),
    }


def _reserve_attempt(conn: sqlite3.Connection, key: str) -> int:
    """Count an attempt before checking the password, so parallel guesses cannot beat the limit."""
    now = _now()
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("DELETE FROM auth_login_attempts WHERE last_attempt_at <= ?", (now - LOCKOUT_SECONDS,))
    row = conn.execute("SELECT failed_count, last_attempt_at FROM auth_login_attempts WHERE login_key = ?", (key,)).fetchone()
    if row and row["failed_count"] >= MAX_FAILED_ATTEMPTS:
        conn.commit()
        minutes = max(1, (row["last_attempt_at"] + LOCKOUT_SECONDS - now + 59) // 60)
        raise ComplianceError(
            f"Too many failed attempts. Try again in {minutes} minute{'s' if minutes != 1 else ''}.", 429, "TOO_MANY_ATTEMPTS"
        )
    conn.execute(
        """INSERT INTO auth_login_attempts (login_key, failed_count, last_attempt_at) VALUES (?, 1, ?)
           ON CONFLICT(login_key) DO UPDATE SET failed_count = failed_count + 1, last_attempt_at = excluded.last_attempt_at""",
        (key, now),
    )
    conn.commit()
    return (row["failed_count"] if row else 0) + 1


def _clear_attempts(conn: sqlite3.Connection, key: str) -> None:
    conn.execute("DELETE FROM auth_login_attempts WHERE login_key = ?", (key,))


def create_session(conn: sqlite3.Connection, user_id: str) -> str:
    """Start a session and return its token. Only a hash of the token is stored."""
    token = secrets.token_urlsafe(32)
    now = _now()
    conn.execute(
        "DELETE FROM auth_sessions WHERE created_at <= ? OR last_seen_at <= ?",
        (now - SESSION_MAX_SECONDS, now - SESSION_IDLE_SECONDS),
    )
    conn.execute(
        "INSERT INTO auth_sessions (token_hash, user_id, created_at, last_seen_at) VALUES (?, ?, ?, ?)",
        (sha256_hex(token), user_id, now, now),
    )
    return token


def resolve_session(conn: sqlite3.Connection, token: str) -> dict[str, Any] | None:
    """Return the signed-in user for a session token, re-checking account status every time."""
    if not token:
        return None
    now = _now()
    row = conn.execute(
        "SELECT * FROM auth_sessions WHERE token_hash = ? AND created_at > ? AND last_seen_at > ?",
        (sha256_hex(token), now - SESSION_MAX_SECONDS, now - SESSION_IDLE_SECONDS),
    ).fetchone()
    if row is None:
        return None
    principal = load_principal(conn, row["user_id"])
    if principal and now - row["last_seen_at"] >= SESSION_TOUCH_SECONDS:
        conn.execute("UPDATE auth_sessions SET last_seen_at = ? WHERE token_hash = ?", (now, row["token_hash"]))
        conn.commit()
    return principal


def sign_in(conn: sqlite3.Connection, identifier: str, password: str, old_token: str = "") -> tuple[str, dict[str, Any]]:
    """Check a username or email and password, then start a new session."""
    identifier = identifier.strip().lower()[:254]
    user = conn.execute(
        """SELECT u.id, u.username, c.password_hash FROM admin_users u
           LEFT JOIN auth_credentials c ON c.user_id = u.id
           WHERE LOWER(u.username) = ? OR LOWER(u.email) = ? ORDER BY LOWER(u.username) = ? DESC LIMIT 1""",
        (identifier, identifier, identifier),
    ).fetchone()
    if user:
        current_user.set(user["username"])  # So the log shows whose account was tried.
    key = user["id"] if user else f"unknown:{identifier}"
    failures = _reserve_attempt(conn, key)

    if not verify_password(password, user["password_hash"] if user else None):
        if user:
            append_audit_log(
                conn, user["username"], "unauthenticated", "LOGIN_FAILED", "user", user["id"], None,
                {"attempt": failures, "locked": failures >= MAX_FAILED_ATTEMPTS},
            )
            conn.commit()
            logger.warning("Sign-in failed: wrong password", extra={"category": "auth"})
        else:
            # The typed name is not logged: people sometimes type a password there by mistake.
            logger.warning("Sign-in failed for an unknown username", extra={"category": "auth"})
        raise ComplianceError("Incorrect username or password", 401, "INVALID_CREDENTIALS")

    principal = load_principal(conn, user["id"])
    if principal is None:
        raise ComplianceError("This account is not active. Contact your administrator.", 403, "ACCOUNT_INACTIVE")

    append_audit_log(conn, principal["name"], principal["role"], "LOGIN_SUCCEEDED", "user", user["id"])
    _clear_attempts(conn, key)
    conn.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (sha256_hex(old_token),))
    conn.execute("UPDATE admin_users SET last_login_at = ? WHERE id = ?", (utc_now_iso(), user["id"]))
    token = create_session(conn, user["id"])
    conn.commit()
    logger.info("Signed in", extra={"category": "auth"})
    return token, principal


def sign_out(conn: sqlite3.Connection, token: str) -> None:
    principal = resolve_session(conn, token)
    if principal:
        append_audit_log(conn, principal["name"], principal["role"], "LOGOUT", "user", principal["user_id"])
    conn.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (sha256_hex(token),))
    conn.commit()
    if principal:
        current_user.set(principal["username"])
        logger.info("Signed out", extra={"category": "auth"})


def set_password(conn: sqlite3.Connection, user_id: str, password: str, must_change: bool) -> None:
    """Store a new password, end the user's sessions and lift any lockout. The caller commits."""
    user = conn.execute("SELECT username, email FROM admin_users WHERE id = ?", (user_id,)).fetchone()
    validate_password(password, user["username"], user["email"])
    conn.execute(
        """INSERT INTO auth_credentials (user_id, password_hash, must_change_password, password_changed_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET password_hash = excluded.password_hash,
               must_change_password = excluded.must_change_password, password_changed_at = excluded.password_changed_at""",
        (user_id, hash_password(password), int(must_change), utc_now_iso()),
    )
    conn.execute("DELETE FROM auth_sessions WHERE user_id = ?", (user_id,))
    _clear_attempts(conn, user_id)


def change_own_password(conn: sqlite3.Connection, principal: dict[str, Any], current: str, new: str) -> str:
    """Change the signed-in user's password, end all their sessions and return a fresh token."""
    user_id = principal["user_id"]
    stored = conn.execute("SELECT password_hash FROM auth_credentials WHERE user_id = ?", (user_id,)).fetchone()
    _reserve_attempt(conn, user_id)
    if not verify_password(current, stored["password_hash"]):
        raise ValidationError("Your current password is incorrect", code="INVALID_CREDENTIALS")
    _clear_attempts(conn, user_id)
    conn.commit()
    if new == current:
        raise ValidationError("Choose a password that is different from your current one")
    set_password(conn, user_id, new, must_change=False)
    append_audit_log(conn, principal["name"], principal["role"], "PASSWORD_CHANGED", "user", user_id)
    token = create_session(conn, user_id)
    conn.commit()
    logger.info("Password changed", extra={"category": "auth"})
    return token


def ensure_admin_remains(conn: sqlite3.Connection) -> None:
    """Reject a pending change that would leave nobody able to sign in and manage access."""
    if conn.execute("SELECT 1 FROM auth_credentials LIMIT 1").fetchone() is None:
        return
    if conn.execute(f"{_PRINCIPAL_SQL} AND r.can_manage_admin = 1 LIMIT 1").fetchone() is None:
        raise ValidationError("This would leave no administrator able to sign in", code="LAST_ADMIN")
