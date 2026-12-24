"""Favourite pages: saved per user, limited to five and only for pages the user can open."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from app.config import SETTINGS
from app.seed import empty_workspace
from app.services.favourites_service import ADMIN_PAGES, MAX_FAVOURITES, PAGES
from tests.base import ROLE_USERS, HttpApiTestCase

FIVE = ["risks", "controls", "audit-heatmap", "issues", "evidence"]


class FavouritesTests(HttpApiTestCase):
    def save(self, page: Any, favourite: Any = True, role: str | None = "owner") -> tuple[int, dict[str, Any]]:
        return self.request_json("POST", "/api/auth/favourites", {"page": page, "favourite": favourite}, role=role)

    def favourites(self, role: str = "owner") -> list[str]:
        return self.request_json("GET", "/api/auth/me", role=role)[1]["favourites"]

    def test_saved_in_order_for_one_user_only_and_kept(self) -> None:
        self.assertEqual(self.favourites(), [])
        for page in FIVE:
            self.assertEqual(self.save(page)[0], 200)
        self.assertEqual(self.save("risks"), (200, {"favourites": FIVE}))  # Saving twice changes nothing.
        self.assertEqual(self.favourites(), FIVE)
        self.assertEqual(self.favourites("dpo"), [])
        self.assertEqual(self.save("risks", role="auditor")[0], 200)  # Read-only roles have favourites too.
        empty_workspace()
        self.assertEqual(self.favourites(), FIVE)

    def test_sixth_is_refused_until_one_is_removed(self) -> None:
        for page in FIVE:
            self.save(page)
        st, res = self.save("policies")
        self.assertEqual((st, res["code"]), (409, "FAVOURITES_FULL"))
        self.assertEqual(self.save("controls", False)[1]["favourites"], ["risks", "audit-heatmap", "issues", "evidence"])
        self.assertEqual(self.save("policies")[1]["favourites"][-1], "policies")

    def test_requests_at_once_cannot_pass_the_limit(self) -> None:
        with ThreadPoolExecutor(8) as pool:
            statuses = list(pool.map(lambda page: self.save(page)[0], sorted(PAGES)[:8]))
        self.assertEqual((statuses.count(200), statuses.count(409)), (MAX_FAVOURITES, 3))
        self.assertEqual(len(self.favourites()), MAX_FAVOURITES)

    def test_bad_requests_are_refused(self) -> None:
        for page, favourite in (("home", True), ("nope", True), ("", True), (["risks"], True), ("risks", "yes"), ("risks", None)):
            self.assertEqual(self.save(page, favourite)[0], 400, (page, favourite))
        self.assertEqual(self.save("risks", role=None)[0], 401)

    def test_admin_pages_follow_the_users_role(self) -> None:
        self.assertEqual(self.save("logs")[0], 400)
        self.assertEqual(self.save("logs", role="admin")[1]["favourites"], ["logs"])
        self.conn.execute(
            "INSERT INTO admin_user_favourites (user_id, page, added_at) VALUES (?, 'admin', '2026-01-01T00:00:00Z')", (ROLE_USERS["owner"],)
        )
        self.conn.commit()
        self.assertEqual(self.favourites(), [])

    def test_pages_match_the_menu(self) -> None:
        menu = (SETTINGS.static_dir / "js/components/sidebar.js").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'\{ id: "([\w-]+)"', menu)) - {"home"}, PAGES | ADMIN_PAGES)
