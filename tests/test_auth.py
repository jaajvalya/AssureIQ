"""Sign-in, sessions, lockout, temporary passwords & Admin (IAM) access control."""

from __future__ import annotations

import http.client
import json
import re
from http.cookies import SimpleCookie
from typing import Any

from app.api.http_server import AttestraHandler
from app.api.openapi import build_openapi_spec
from app.api.routes.auth_routes import SESSION_COOKIE
from app.db.audit_log import verify_audit_chain
from app.seed import seed_database
from app.services.auth_service import LOCKOUT_SECONDS, MAX_FAILED_ATTEMPTS, SESSION_IDLE_SECONDS, SESSION_MAX_SECONDS
from tests.base import ROLE_USERS, TEST_PASSWORD, HttpApiTestCase

NEW_PASSWORD = "Another-passphrase-2"


class AuthTestCase(HttpApiTestCase):
    def call(
        self, method: str, path: str, body: dict[str, Any] | None = None, token: str = "", headers: dict[str, str] | None = None
    ) -> tuple[int, dict[str, Any], str]:
        """Send a request with a session token and return status, JSON and the raw Set-Cookie header."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            sent = {"Content-Type": "application/json", **(headers or {})}
            if token:
                sent["Cookie"] = f"{SESSION_COOKIE}={token}"
            conn.request(method, path, json.dumps(body or {}) if method == "POST" else None, sent)
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read() or b"{}"), resp.getheader("Set-Cookie") or ""
        finally:
            conn.close()

    def login(self, username: str, password: str = TEST_PASSWORD, token: str = "") -> tuple[int, dict[str, Any], str]:
        st, res, cookie = self.call("POST", "/api/auth/login", {"username": username, "password": password}, token)
        return st, res, SimpleCookie(cookie)[SESSION_COOKIE].value if cookie else ""

    def username(self, role: str) -> str:
        return self.conn.execute("SELECT username FROM admin_users WHERE id = ?", (ROLE_USERS[role],)).fetchone()[0]


class TestAccessWithoutSession(AuthTestCase):
    def test_every_route_needs_sign_in_except_login_and_logout(self) -> None:
        public = set()
        for method, regex, _, access in AttestraHandler.api_router._routes:
            path = re.sub(r"\(\?P<\w+>\[\^/\]\+\)", "X", regex.pattern).strip("^$")
            if access == "public":
                public.add(path)
                continue
            with self.subTest(method=method, path=path):
                st, res, _ = self.call(method, path)
                self.assertEqual((st, res.get("code")), (401, "SIGN_IN_REQUIRED"))
        self.assertEqual(public, {"/api/auth/login", "/api/auth/logout"})

    def test_role_header_and_made_up_tokens_grant_nothing(self) -> None:
        for headers in ({"X-Attestra-Role": "admin"}, {"X-Attestra-Persona": "compliance"}):
            self.assertEqual(self.call("GET", "/api/dashboard", headers=headers)[0], 401)
        self.assertEqual(self.call("GET", "/api/dashboard", token="made-up")[0], 401)
        stored = self.conn.execute("SELECT token_hash FROM auth_sessions LIMIT 1").fetchone()[0]
        self.assertEqual(self.call("GET", "/api/dashboard", token=stored)[0], 401)

    def test_role_header_cannot_change_a_signed_in_users_role(self) -> None:
        st, res, _ = self.call("GET", "/api/auth/me", token=self.sessions["owner"], headers={"X-Attestra-Role": "admin"})
        self.assertEqual((st, res["user"]["role"]), (200, "owner"))


class TestSignIn(AuthTestCase):
    def test_sign_in_by_username_or_email_in_any_case(self) -> None:
        for name in ("pramaan", "PRAMAAN", "pramaan@pramaan.io"):
            with self.subTest(name=name):
                st, res, token = self.login(name)
                self.assertEqual((st, res["user"]["landing_route"]), (200, "admin"))
                self.assertEqual(self.call("GET", "/api/dashboard", token=token)[0], 200)
        self.assertEqual(verify_audit_chain(self.conn)["broken_sequences"], [])

    def test_cookie_flags_and_no_secrets_in_responses(self) -> None:
        _, res, cookie = self.call("POST", "/api/auth/login", {"username": "pramaan", "password": TEST_PASSWORD})
        for flag in ("HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(flag, cookie)
        _, admin, _ = self.call("GET", "/api/admin", token=self.sessions["admin"])
        for payload in (res, admin):
            self.assertNotRegex(json.dumps(payload), r"scrypt|password_hash|token_hash")

    def test_unknown_user_wrong_password_and_no_password_look_the_same(self) -> None:
        self.conn.execute("DELETE FROM auth_credentials WHERE user_id = ?", (ROLE_USERS["dpo"],))
        self.conn.commit()
        results = [self.login("nobody"), self.login("pramaan", "wrong-password"), self.login(self.username("dpo"))]
        self.assertEqual({st for st, _, _ in results}, {401})
        self.assertEqual(len({json.dumps(res) for _, res, _ in results}), 1)

    def test_malformed_sign_in_is_rejected(self) -> None:
        for body in ({}, {"username": "pramaan"}, {"username": 5, "password": "x"}, {"username": "pramaan", "password": ["x"]}):
            with self.subTest(body=body):
                self.assertEqual(self.call("POST", "/api/auth/login", body)[0], 400)

    def test_lockout_blocks_even_the_right_password_then_expires(self) -> None:
        for _ in range(MAX_FAILED_ATTEMPTS):
            self.assertEqual(self.login("pramaan", "wrong-password")[0], 401)
        # The email reaches the same account, so it cannot be used to get extra guesses.
        for name in ("pramaan", "pramaan@pramaan.io"):
            self.assertEqual(self.login(name)[0], 429)
        self.assertEqual(self.login(self.username("owner"))[0], 200)
        self.conn.execute("UPDATE auth_login_attempts SET last_attempt_at = last_attempt_at - ?", (LOCKOUT_SECONDS,))
        self.conn.commit()
        self.assertEqual(self.login("pramaan")[0], 200)

    def test_signing_in_replaces_the_old_session(self) -> None:
        _, _, first = self.login("pramaan")
        _, _, second = self.login("pramaan", token=first)
        self.assertEqual(self.call("GET", "/api/auth/me", token=first)[0], 401)
        self.assertEqual(self.call("GET", "/api/auth/me", token=second)[0], 200)


class TestSessions(AuthTestCase):
    def test_idle_and_absolute_expiry(self) -> None:
        for column, limit in (("last_seen_at", SESSION_IDLE_SECONDS), ("created_at", SESSION_MAX_SECONDS)):
            with self.subTest(column=column):
                _, _, token = self.login("pramaan")
                self.conn.execute(f"UPDATE auth_sessions SET {column} = {column} - ?", (limit,))
                self.conn.commit()
                self.assertEqual(self.call("GET", "/api/auth/me", token=token)[0], 401)

    def test_sign_out_ends_the_session_on_the_server(self) -> None:
        token = self.sessions["owner"]
        st, _, cookie = self.call("POST", "/api/auth/logout", token=token)
        self.assertEqual(st, 200)
        self.assertIn("Max-Age=0", cookie)
        self.assertEqual(self.call("GET", "/api/auth/me", token=token)[0], 401)

    def test_suspension_and_role_changes_apply_immediately(self) -> None:
        admin, owner = self.sessions["admin"], self.sessions["owner"]
        path = f"/api/admin/users/{ROLE_USERS['owner']}/update"
        role_id = self.conn.execute("SELECT role_id FROM admin_users WHERE id = 'USR-ADMIN'").fetchone()[0]
        self.assertEqual(self.call("GET", "/api/admin", token=owner)[0], 403)
        self.assertEqual(self.call("POST", path, {"role_id": role_id}, admin)[0], 200)
        self.assertEqual(self.call("GET", "/api/admin", token=owner)[0], 200)
        self.assertEqual(self.call("POST", path, {"status": "suspended"}, admin)[0], 200)
        self.assertEqual(self.call("GET", "/api/auth/me", token=owner)[0], 401)
        self.assertEqual(self.login(self.username("owner"))[0], 403)


class TestPasswordsAndAdmin(AuthTestCase):
    def test_only_roles_with_admin_rights_can_use_admin(self) -> None:
        # The seeded Compliance role manages access too, alongside the platform administrator.
        for role in ROLE_USERS:
            with self.subTest(role=role):
                allowed = role in ("admin", "compliance")
                self.assertEqual(self.call("GET", "/api/admin", token=self.sessions[role])[0], 200 if allowed else 403)
                st, _, _ = self.call("POST", "/api/admin/groups", {"name": f"Group {role}"}, self.sessions[role])
                self.assertEqual(st, 201 if allowed else 403)

    def test_temporary_password_must_be_replaced_before_anything_else(self) -> None:
        body = {"full_name": "New Person", "email": "new.person@pramaan.io", "role_id": "ROL-002",
                "persona_id": "PER-002", "password": "Temporary-pass-9"}
        st, _, _ = self.call("POST", "/api/admin/users", body, self.sessions["admin"])
        self.assertEqual(st, 201)
        st, res, token = self.login("new.person@pramaan.io", "Temporary-pass-9")
        self.assertEqual((st, res["user"]["must_change_password"]), (200, True))
        st, res, _ = self.call("GET", "/api/dashboard", token=token)
        self.assertEqual((st, res["code"]), (403, "PASSWORD_CHANGE_REQUIRED"))
        change = {"current_password": "Temporary-pass-9", "new_password": NEW_PASSWORD}
        st, _, cookie = self.call("POST", "/api/auth/change-password", change, token)
        self.assertEqual(st, 200)
        fresh = SimpleCookie(cookie)[SESSION_COOKIE].value
        self.assertEqual(self.call("GET", "/api/dashboard", token=fresh)[0], 200)
        self.assertEqual(self.call("GET", "/api/auth/me", token=token)[0], 401)

    def test_password_change_checks(self) -> None:
        token = self.sessions["admin"]
        for current, new in (("wrong-password", NEW_PASSWORD), (TEST_PASSWORD, TEST_PASSWORD), (TEST_PASSWORD, "short"),
                             (TEST_PASSWORD, "password123"), (TEST_PASSWORD, "pramaan@pramaan.io"), (TEST_PASSWORD, "aaaaaaaaaaaa")):
            with self.subTest(new=new):
                st, _, _ = self.call("POST", "/api/auth/change-password", {"current_password": current, "new_password": new}, token)
                self.assertEqual(st, 400)
        self.assertEqual(self.login("pramaan")[0], 200)

    def test_last_administrator_cannot_be_locked_out(self) -> None:
        admin = self.sessions["admin"]
        # Leave the platform administrator as the only person who can sign in and manage access.
        self.conn.execute("DELETE FROM auth_credentials WHERE user_id != 'USR-ADMIN'")
        self.conn.commit()
        user = self.conn.execute("SELECT role_id, persona_id FROM admin_users WHERE id = 'USR-ADMIN'").fetchone()
        for path, body in (
            ("users/USR-ADMIN", {"status": "suspended"}),
            ("users/USR-ADMIN", {"role_id": "ROL-003"}),
            (f"roles/{user['role_id']}", {"can_manage_admin": False}),
            (f"personas/{user['persona_id']}", {"status": "inactive"}),
        ):
            with self.subTest(path=path, body=body):
                st, _, _ = self.call("POST", f"/api/admin/{path}/update", body, admin)
                self.assertEqual(st, 400)
                self.assertEqual(self.call("GET", "/api/admin", token=admin)[0], 200)

    def test_reseed_keeps_passwords(self) -> None:
        self.conn.commit()
        seed_database(force=True)
        self.assertEqual(self.login("pramaan")[0], 200)

    def test_sign_in_is_recorded_under_the_real_user(self) -> None:
        self.login("pramaan")
        row = self.conn.execute("SELECT actor FROM audit_log WHERE action = 'LOGIN_SUCCEEDED' ORDER BY rowid DESC").fetchone()
        self.assertEqual(row["actor"], "Attestra Administrator")

    def test_auth_routes_are_documented(self) -> None:
        paths = build_openapi_spec()["paths"]
        for name in ("login", "logout", "me", "favourites", "change-password"):
            self.assertIn(f"/api/auth/{name}", paths)
