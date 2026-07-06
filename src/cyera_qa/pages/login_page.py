"""Login page object (apps/web/src/routes/LoginPage.tsx)."""

from __future__ import annotations

from playwright.sync_api import Page


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def goto(self) -> None:
        self.page.goto("/login")

    def login(self, username: str, password: str) -> None:
        # Field labelled "Email Address" maps to the username input.
        self.page.locator("#username").fill(username)
        self.page.locator("#password").fill(password)
        self.page.get_by_role("button", name="Sign in").click()
        self.page.wait_for_url("**/policies")
