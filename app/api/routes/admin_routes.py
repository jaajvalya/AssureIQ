"""Admin IAM Setup Routes — 1. Persona, 2. User Group, 3. Users, 4. Role."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any

from app.api.router import JsonResponse, RequestContext, Router
from app.core.crypto import new_id, utc_now_iso
from app.core.errors import NotFoundError, ValidationError
from app.core.rbac import require_admin, require_admin_write
from app.db.audit_log import append_audit_log
from app.db.connection import row_to_dict, rows_to_list
from app.seed.admin_seed import ALL_PERMISSIONS, seed_admin_iam
from app.services.auth_service import ensure_admin_remains, set_password


def _slug(val: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", val.strip().lower()).strip("_")
    return s or "custom"


def _build_admin_payload(conn: sqlite3.Connection) -> dict[str, Any]:
    seed_admin_iam(conn, utc_now_iso())

    roles_raw = rows_to_list(conn.execute("SELECT * FROM admin_roles ORDER BY id ASC").fetchall())
    personas_raw = rows_to_list(conn.execute("SELECT * FROM admin_personas ORDER BY id ASC").fetchall())
    groups_raw = rows_to_list(conn.execute("SELECT * FROM admin_groups ORDER BY id ASC").fetchall())
    users_raw = rows_to_list(conn.execute("SELECT * FROM admin_users ORDER BY id ASC").fetchall())
    memberships = rows_to_list(conn.execute("SELECT * FROM admin_user_groups").fetchall())
    users_with_password = {r["user_id"] for r in conn.execute("SELECT user_id FROM auth_credentials").fetchall()}

    role_by_id = {r["id"]: r for r in roles_raw}
    persona_by_id = {p["id"]: p for p in personas_raw}
    group_by_id = {g["id"]: g for g in groups_raw}
    user_by_id = {u["id"]: u for u in users_raw}

    user_groups_map: dict[str, list[str]] = {}
    group_users_map: dict[str, list[str]] = {}
    for m in memberships:
        user_groups_map.setdefault(m["user_id"], []).append(m["group_id"])
        group_users_map.setdefault(m["group_id"], []).append(m["user_id"])

    role_user_counts: dict[str, int] = {}
    persona_user_counts: dict[str, int] = {}
    for u in users_raw:
        if u.get("role_id"):
            role_user_counts[u["role_id"]] = role_user_counts.get(u["role_id"], 0) + 1
        if u.get("persona_id"):
            persona_user_counts[u["persona_id"]] = persona_user_counts.get(u["persona_id"], 0) + 1

    roles: list[dict[str, Any]] = []
    for r in roles_raw:
        item = dict(r)
        try:
            item["permissions"] = json.loads(item.get("permissions_json") or "[]")
        except json.JSONDecodeError:
            item["permissions"] = []
        item["readonly_management"] = bool(item["readonly_management"])
        item["can_approve_second_line"] = bool(item["can_approve_second_line"])
        item["can_approve_high_risk_exception"] = bool(item["can_approve_high_risk_exception"])
        item["can_write_auditor_findings"] = bool(item["can_write_auditor_findings"])
        item["can_manage_admin"] = bool(item["can_manage_admin"])
        item["user_count"] = role_user_counts.get(item["id"], 0)
        roles.append(item)

    personas: list[dict[str, Any]] = []
    for p in personas_raw:
        item = dict(p)
        role_ref = role_by_id.get(item.get("default_role_id"))
        item["default_role_name"] = role_ref["name"] if role_ref else "—"
        item["default_role_code"] = role_ref["code"] if role_ref else "—"
        item["is_system"] = bool(item["is_system"])
        item["user_count"] = persona_user_counts.get(item["id"], 0)
        personas.append(item)

    groups: list[dict[str, Any]] = []
    for g in groups_raw:
        item = dict(g)
        role_ref = role_by_id.get(item.get("default_role_id"))
        item["default_role_name"] = role_ref["name"] if role_ref else "—"
        m_ids = group_users_map.get(item["id"], [])
        item["member_ids"] = m_ids
        item["member_count"] = len(m_ids)
        item["members"] = [
            {"id": uid, "full_name": user_by_id[uid]["full_name"], "email": user_by_id[uid]["email"]}
            for uid in m_ids
            if uid in user_by_id
        ]
        groups.append(item)

    users: list[dict[str, Any]] = []
    for u in users_raw:
        item = dict(u)
        role_ref = role_by_id.get(item.get("role_id"))
        pers_ref = persona_by_id.get(item.get("persona_id"))
        g_ids = user_groups_map.get(item["id"], [])
        item["role_name"] = role_ref["name"] if role_ref else "—"
        item["role_code"] = role_ref["code"] if role_ref else "—"
        item["persona_name"] = pers_ref["name"] if pers_ref else "—"
        item["persona_color"] = pers_ref["accent_color"] if pers_ref else "#2563EB"
        item["group_ids"] = g_ids
        item["group_names"] = [group_by_id[gid]["name"] for gid in g_ids if gid in group_by_id]
        item["mfa_enabled"] = bool(item["mfa_enabled"])
        item["has_password"] = item["id"] in users_with_password
        users.append(item)

    active_users = [u for u in users if u["status"] == "active"]
    mfa_count = sum(1 for u in active_users if u["mfa_enabled"])

    return {
        "summary": {
            "personas_total": len(personas),
            "personas_active": sum(1 for p in personas if p["status"] == "active"),
            "groups_total": len(groups),
            "groups_active": sum(1 for g in groups if g["status"] == "active"),
            "memberships_total": len(memberships),
            "users_total": len(users),
            "users_active": len(active_users),
            "mfa_pct": round((mfa_count / max(1, len(active_users))) * 100, 1),
            "roles_total": len(roles),
            "roles_active": sum(1 for r in roles if r["status"] == "active"),
            "sod_guarded_roles": sum(1 for r in roles if r["readonly_management"] or r["can_approve_second_line"] or r["can_approve_high_risk_exception"]),
        },
        "all_permissions": ALL_PERMISSIONS,
        "personas": personas,
        "groups": groups,
        "users": users,
        "roles": roles,
    }


def register_admin_routes(router: Router) -> None:
    @router.get("/api/admin")
    def get_admin_directory(ctx: RequestContext) -> JsonResponse:
        require_admin(ctx.persona)
        return JsonResponse(_build_admin_payload(ctx.conn))

    # --- 1. Persona ---
    @router.post("/api/admin/personas")
    def create_persona(ctx: RequestContext) -> JsonResponse:
        require_admin_write(ctx.persona, ctx.conn, "CREATE_PERSONA", "PER")
        b = ctx.body
        name = (b.get("name") or "").strip()
        title = (b.get("title") or "").strip()
        if not name or not title:
            raise ValidationError("Persona name and title are required")

        key = _slug(b.get("key") or name)
        dup = ctx.conn.execute("SELECT id FROM admin_personas WHERE key = ?", (key,)).fetchone()
        if dup:
            raise ValidationError(f"Persona key '{key}' already exists")

        pid = new_id("PER")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO admin_personas (
                   id, key, name, title, line_of_defense, default_role_id, accent_color,
                   landing_route, description, is_system, status, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'active', ?, ?)""",
            (
                pid,
                key,
                name,
                title,
                (b.get("line_of_defense") or "Second Line").strip(),
                b.get("default_role_id") or None,
                (b.get("accent_color") or "#2563EB").strip(),
                (b.get("landing_route") or "home").strip(),
                (b.get("description") or "").strip(),
                now,
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_PERSONA_CREATED",
            "persona", pid, None, {"key": key, "name": name, "default_role_id": b.get("default_role_id")},
        )
        ctx.conn.commit()
        created = row_to_dict(ctx.conn.execute("SELECT * FROM admin_personas WHERE id = ?", (pid,)).fetchone())
        return JsonResponse({"id": pid, "persona": created}, status=201)

    @router.post("/api/admin/personas/{persona_id}/update")
    def update_persona(ctx: RequestContext) -> JsonResponse:
        persona_id = ctx.params["persona_id"]
        require_admin_write(ctx.persona, ctx.conn, "UPDATE_PERSONA", persona_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM admin_personas WHERE id = ?", (persona_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"Persona '{persona_id}' not found")

        b = ctx.body
        status = (b.get("status") or existing["status"]).strip().lower()
        if status not in {"active", "inactive"}:
            raise ValidationError("status must be active or inactive")

        now = utc_now_iso()
        ctx.conn.execute(
            """UPDATE admin_personas
               SET name = ?, title = ?, line_of_defense = ?, default_role_id = ?,
                   accent_color = ?, landing_route = ?, description = ?, status = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("name") or existing["name"]).strip(),
                (b.get("title") or existing["title"]).strip(),
                (b.get("line_of_defense") or existing["line_of_defense"]).strip(),
                b.get("default_role_id") if "default_role_id" in b else existing["default_role_id"],
                (b.get("accent_color") or existing["accent_color"]).strip(),
                (b.get("landing_route") or existing["landing_route"]).strip(),
                (b.get("description") if b.get("description") is not None else existing["description"]).strip(),
                status,
                now,
                persona_id,
            ),
        )
        ensure_admin_remains(ctx.conn)
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_PERSONA_UPDATED",
            "persona", persona_id, {"status": existing["status"]}, {"status": status, "name": b.get("name") or existing["name"]},
        )
        ctx.conn.commit()
        updated = row_to_dict(ctx.conn.execute("SELECT * FROM admin_personas WHERE id = ?", (persona_id,)).fetchone())
        return JsonResponse({"id": persona_id, "persona": updated})

    # --- 2. User Group ---
    @router.post("/api/admin/groups")
    def create_group(ctx: RequestContext) -> JsonResponse:
        require_admin_write(ctx.persona, ctx.conn, "CREATE_USER_GROUP", "GRP")
        b = ctx.body
        name = (b.get("name") or "").strip()
        if not name:
            raise ValidationError("User group name is required")

        gid = new_id("GRP")
        code = (b.get("code") or f"GRP-{_slug(name)[:12]}").strip().upper()
        dup = ctx.conn.execute("SELECT id FROM admin_groups WHERE code = ?", (code,)).fetchone()
        if dup:
            raise ValidationError(f"Group code '{code}' already exists")

        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO admin_groups (
                   id, code, name, description, group_type, default_role_id, owner,
                   edp_scope, status, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
            (
                gid,
                code,
                name,
                (b.get("description") or "").strip(),
                (b.get("group_type") or "Functional").strip(),
                b.get("default_role_id") or None,
                (b.get("owner") or ctx.persona["name"]).strip(),
                (b.get("edp_scope") or "All Areas (A01–A10)").strip(),
                now,
                now,
            ),
        )
        for uid in b.get("member_ids") or []:
            ctx.conn.execute(
                "INSERT OR IGNORE INTO admin_user_groups (user_id, group_id, added_by, added_at) VALUES (?, ?, ?, ?)",
                (uid, gid, ctx.persona["name"], now),
            )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_GROUP_CREATED",
            "user_group", gid, None, {"code": code, "name": name, "members": len(b.get("member_ids") or [])},
        )
        ctx.conn.commit()
        created = row_to_dict(ctx.conn.execute("SELECT * FROM admin_groups WHERE id = ?", (gid,)).fetchone())
        return JsonResponse({"id": gid, "group": created}, status=201)

    @router.post("/api/admin/groups/{group_id}/update")
    def update_group(ctx: RequestContext) -> JsonResponse:
        group_id = ctx.params["group_id"]
        require_admin_write(ctx.persona, ctx.conn, "UPDATE_USER_GROUP", group_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM admin_groups WHERE id = ?", (group_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"User group '{group_id}' not found")

        b = ctx.body
        status = (b.get("status") or existing["status"]).strip().lower()
        if status not in {"active", "inactive"}:
            raise ValidationError("status must be active or inactive")

        now = utc_now_iso()
        ctx.conn.execute(
            """UPDATE admin_groups
               SET name = ?, description = ?, group_type = ?, default_role_id = ?,
                   owner = ?, edp_scope = ?, status = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("name") or existing["name"]).strip(),
                (b.get("description") if b.get("description") is not None else existing["description"]).strip(),
                (b.get("group_type") or existing["group_type"]).strip(),
                b.get("default_role_id") if "default_role_id" in b else existing["default_role_id"],
                (b.get("owner") or existing["owner"]).strip(),
                (b.get("edp_scope") or existing["edp_scope"]).strip(),
                status,
                now,
                group_id,
            ),
        )
        if "member_ids" in b and isinstance(b["member_ids"], list):
            ctx.conn.execute("DELETE FROM admin_user_groups WHERE group_id = ?", (group_id,))
            for uid in b["member_ids"]:
                ctx.conn.execute(
                    "INSERT OR IGNORE INTO admin_user_groups (user_id, group_id, added_by, added_at) VALUES (?, ?, ?, ?)",
                    (uid, group_id, ctx.persona["name"], now),
                )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_GROUP_UPDATED",
            "user_group", group_id, {"status": existing["status"]},
            {"status": status, "member_count": len(b.get("member_ids") or []) if "member_ids" in b else None},
        )
        ctx.conn.commit()
        updated = row_to_dict(ctx.conn.execute("SELECT * FROM admin_groups WHERE id = ?", (group_id,)).fetchone())
        return JsonResponse({"id": group_id, "group": updated})

    # --- 3. Users ---
    @router.post("/api/admin/users")
    def create_user(ctx: RequestContext) -> JsonResponse:
        require_admin_write(ctx.persona, ctx.conn, "CREATE_USER", "USR")
        b = ctx.body
        full_name = (b.get("full_name") or "").strip()
        email = (b.get("email") or "").strip().lower()
        if not full_name or not email or "@" not in email:
            raise ValidationError("Valid full_name and email are required")

        username = _slug(b.get("username") or email.split("@")[0])
        dup = ctx.conn.execute("SELECT id FROM admin_users WHERE email = ? OR username = ?", (email, username)).fetchone()
        if dup:
            raise ValidationError(f"User with email '{email}' or username '{username}' already exists")

        uid = new_id("USR")
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO admin_users (
                   id, username, full_name, email, job_title, department,
                   persona_id, role_id, mfa_enabled, sso_provider, status,
                   last_login_at, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', NULL, ?, ?)""",
            (
                uid,
                username,
                full_name,
                email,
                (b.get("job_title") or "Compliance Analyst").strip(),
                (b.get("department") or "Enterprise Compliance").strip(),
                b.get("persona_id") or None,
                b.get("role_id") or None,
                1 if b.get("mfa_enabled", True) else 0,
                (b.get("sso_provider") or "Okta SAML").strip(),
                now,
                now,
            ),
        )
        for gid in b.get("group_ids") or []:
            ctx.conn.execute(
                "INSERT OR IGNORE INTO admin_user_groups (user_id, group_id, added_by, added_at) VALUES (?, ?, ?, ?)",
                (uid, gid, ctx.persona["name"], now),
            )
        if b.get("password"):
            set_password(ctx.conn, uid, b["password"], must_change=True)
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_USER_PROVISIONED", "user", uid, None,
            {
                "email": email, "role_id": b.get("role_id"), "persona_id": b.get("persona_id"),
                "password_set": bool(b.get("password")),
            },
        )
        ctx.conn.commit()
        created = row_to_dict(ctx.conn.execute("SELECT * FROM admin_users WHERE id = ?", (uid,)).fetchone())
        return JsonResponse({"id": uid, "user": created}, status=201)

    @router.post("/api/admin/users/{user_id}/update")
    def update_user(ctx: RequestContext) -> JsonResponse:
        user_id = ctx.params["user_id"]
        require_admin_write(ctx.persona, ctx.conn, "UPDATE_USER", user_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM admin_users WHERE id = ?", (user_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"User '{user_id}' not found")

        b = ctx.body
        status = (b.get("status") or existing["status"]).strip().lower()
        if status not in {"active", "suspended", "offboarded"}:
            raise ValidationError("status must be active, suspended, or offboarded")

        now = utc_now_iso()
        ctx.conn.execute(
            """UPDATE admin_users
               SET full_name = ?, job_title = ?, department = ?, persona_id = ?, role_id = ?,
                   mfa_enabled = ?, sso_provider = ?, status = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("full_name") or existing["full_name"]).strip(),
                (b.get("job_title") or existing["job_title"]).strip(),
                (b.get("department") or existing["department"]).strip(),
                b.get("persona_id") if "persona_id" in b else existing["persona_id"],
                b.get("role_id") if "role_id" in b else existing["role_id"],
                1 if b.get("mfa_enabled", bool(existing["mfa_enabled"])) else 0,
                (b.get("sso_provider") or existing["sso_provider"]).strip(),
                status,
                now,
                user_id,
            ),
        )
        if "group_ids" in b and isinstance(b["group_ids"], list):
            ctx.conn.execute("DELETE FROM admin_user_groups WHERE user_id = ?", (user_id,))
            for gid in b["group_ids"]:
                ctx.conn.execute(
                    "INSERT OR IGNORE INTO admin_user_groups (user_id, group_id, added_by, added_at) VALUES (?, ?, ?, ?)",
                    (user_id, gid, ctx.persona["name"], now),
                )
        if b.get("password"):
            if user_id == ctx.persona["user_id"]:
                raise ValidationError("Use Change password in the top-right menu to change your own password")
            set_password(ctx.conn, user_id, b["password"], must_change=True)
        if status != "active":
            ctx.conn.execute("DELETE FROM auth_sessions WHERE user_id = ?", (user_id,))
        ensure_admin_remains(ctx.conn)
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_USER_UPDATED",
            "user", user_id,
            {"role_id": existing["role_id"], "status": existing["status"]},
            {"role_id": b.get("role_id", existing["role_id"]), "status": status, "password_reset": bool(b.get("password"))},
        )
        ctx.conn.commit()
        updated = row_to_dict(ctx.conn.execute("SELECT * FROM admin_users WHERE id = ?", (user_id,)).fetchone())
        return JsonResponse({"id": user_id, "user": updated})

    # --- 4. Role ---
    @router.post("/api/admin/roles")
    def create_role(ctx: RequestContext) -> JsonResponse:
        require_admin_write(ctx.persona, ctx.conn, "CREATE_ROLE", "ROL")
        b = ctx.body
        name = (b.get("name") or "").strip()
        if not name:
            raise ValidationError("Role name is required")

        rid = new_id("ROL")
        code = (b.get("code") or f"ROLE-{_slug(name)[:10]}").strip().upper()
        dup = ctx.conn.execute("SELECT id FROM admin_roles WHERE code = ?", (code,)).fetchone()
        if dup:
            raise ValidationError(f"Role code '{code}' already exists")

        perms = [p for p in (b.get("permissions") or []) if isinstance(p, str)]
        now = utc_now_iso()
        ctx.conn.execute(
            """INSERT INTO admin_roles (
                   id, code, name, line_of_defense, description,
                   readonly_management, can_approve_second_line, can_approve_high_risk_exception,
                   can_write_auditor_findings, can_manage_admin, permissions_json,
                   status, created_at, updated_at
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
            (
                rid,
                code,
                name,
                (b.get("line_of_defense") or "Second Line").strip(),
                (b.get("description") or "").strip(),
                1 if b.get("readonly_management", False) else 0,
                1 if b.get("can_approve_second_line", False) else 0,
                1 if b.get("can_approve_high_risk_exception", False) else 0,
                1 if b.get("can_write_auditor_findings", False) else 0,
                1 if b.get("can_manage_admin", False) else 0,
                json.dumps(perms),
                now,
                now,
            ),
        )
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_ROLE_CREATED",
            "role", rid, None, {"code": code, "name": name, "permissions": perms},
        )
        ctx.conn.commit()
        created = row_to_dict(ctx.conn.execute("SELECT * FROM admin_roles WHERE id = ?", (rid,)).fetchone())
        return JsonResponse({"id": rid, "role": created}, status=201)

    @router.post("/api/admin/roles/{role_id}/update")
    def update_role(ctx: RequestContext) -> JsonResponse:
        role_id = ctx.params["role_id"]
        require_admin_write(ctx.persona, ctx.conn, "UPDATE_ROLE", role_id)
        existing = row_to_dict(ctx.conn.execute("SELECT * FROM admin_roles WHERE id = ?", (role_id,)).fetchone())
        if not existing:
            raise NotFoundError(f"Role '{role_id}' not found")

        b = ctx.body
        status = (b.get("status") or existing["status"]).strip().lower()
        if status not in {"active", "inactive"}:
            raise ValidationError("status must be active or inactive")

        perms_json = json.dumps(b["permissions"]) if isinstance(b.get("permissions"), list) else existing["permissions_json"]
        now = utc_now_iso()
        ctx.conn.execute(
            """UPDATE admin_roles
               SET name = ?, line_of_defense = ?, description = ?,
                   readonly_management = ?, can_approve_second_line = ?,
                   can_approve_high_risk_exception = ?, can_write_auditor_findings = ?,
                   can_manage_admin = ?, permissions_json = ?, status = ?, updated_at = ?
               WHERE id = ?""",
            (
                (b.get("name") or existing["name"]).strip(),
                (b.get("line_of_defense") or existing["line_of_defense"]).strip(),
                (b.get("description") if b.get("description") is not None else existing["description"]).strip(),
                1 if b.get("readonly_management", bool(existing["readonly_management"])) else 0,
                1 if b.get("can_approve_second_line", bool(existing["can_approve_second_line"])) else 0,
                1 if b.get("can_approve_high_risk_exception", bool(existing["can_approve_high_risk_exception"])) else 0,
                1 if b.get("can_write_auditor_findings", bool(existing["can_write_auditor_findings"])) else 0,
                1 if b.get("can_manage_admin", bool(existing["can_manage_admin"])) else 0,
                perms_json,
                status,
                now,
                role_id,
            ),
        )
        ensure_admin_remains(ctx.conn)
        append_audit_log(
            ctx.conn, ctx.persona["name"], ctx.persona["role"], "ADMIN_ROLE_UPDATED",
            "role", role_id,
            {"status": existing["status"]},
            {"status": status, "name": b.get("name") or existing["name"]},
        )
        ctx.conn.commit()
        updated = row_to_dict(ctx.conn.execute("SELECT * FROM admin_roles WHERE id = ?", (role_id,)).fetchone())
        return JsonResponse({"id": role_id, "role": updated})
