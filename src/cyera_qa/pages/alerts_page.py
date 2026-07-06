"""Alerts list page object (AlertsPage.tsx + AlertsTable.tsx)."""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class AlertsPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def goto(self) -> None:
        self.page.goto("/alerts")
        self.page.get_by_test_id("alerts-page").wait_for()

    def _table(self) -> Locator:
        return self.page.locator('table[aria-label="Alerts list"]')

    def rows(self) -> Locator:
        return self._table().locator("tbody tr")

    def open_alert_by_asset(self, asset_display_name: str) -> None:
        """Open an alert by its unique asset display name (shown in the row)."""
        self.rows().filter(has_text=asset_display_name).first.click()
        self.page.get_by_role("dialog").wait_for()
