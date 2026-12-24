"""Pages each user keeps at the top of their own menu."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.core.crypto import utc_now_iso
from app.core.errors import ComplianceError, ValidationError

MAX_FAVOURITES = 5

# Must match the menu in app/static/js/components/sidebar.js. Home is always at the top already.
PAGES = frozenset({
    "edp-governance", "gov-councils", "gov-domains", "edp-areas",
    "obligations", "controls", "policies", "monitoring", "configuration",
    "risks", "exceptions", "incidents", "issues",
    "audit-flow", "audit-findings", "audit-heatmap", "audit-report-executive", "audit-report-technology",
    "evidence", "assurance", "governance",
})
ADMIN_PAGES = frozenset({"admin", "connectors", "logs"})


def list_favourites(conn: sqlite3.Connection, persona: dict[str, Any]) -> list[str]:
    """The user's favourites, oldest first, without pages their role can no longer open."""
    allowed = PAGES | ADMIN_PAGES if persona["can_manage_admin"] else PAGES
    rows = conn.execute("SELECT page FROM admin_user_favourites WHERE user_id = ? ORDER BY rowid", (persona["user_id"],)).fetchall()
    return [r["page"] for r in rows if r["page"] in allowed]


def set_favourite(conn: sqlite3.Connection, persona: dict[str, Any], page: str, favourite: bool) -> list[str]:
    """Add or remove one page and return the new list. Repeating a request changes nothing."""
    if page not in PAGES and not (page in ADMIN_PAGES and persona["can_manage_admin"]):
        raise ValidationError("This page can't be a favourite")
    conn.execute("BEGIN IMMEDIATE")  # So two requests at once cannot pass the limit.
    if not favourite:
        conn.execute("DELETE FROM admin_user_favourites WHERE user_id = ? AND page = ?", (persona["user_id"], page))
    else:
        current = list_favourites(conn, persona)
        if page not in current:
            if len(current) >= MAX_FAVOURITES:
                raise ComplianceError(
                    f"You can save up to {MAX_FAVOURITES} favourites. Remove one first.", 409, "FAVOURITES_FULL"
                )
            conn.execute(
                "INSERT INTO admin_user_favourites (user_id, page, added_at) VALUES (?, ?, ?)",
                (persona["user_id"], page, utc_now_iso()),
            )
    conn.commit()
    return list_favourites(conn, persona)
