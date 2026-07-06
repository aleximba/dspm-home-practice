"""Alert details drawer page object (AlertDetailsDrawer.tsx)."""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class StatusLabel:
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    AWAITING_VERIFICATION = "Awaiting User Verification"
    RESOLVED = "Resolved"
    REOPEN = "Reopened"


class AlertDrawer:
    """Status/severity/assignee use a custom SingleSelect (a button opening a
    role=listbox of role=option). The Remediation section is a collapsible
    whose toggle button is named "Remediation"."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def dialog(self) -> Locator:
        return self.page.get_by_role("dialog")

    def _select_option(self, trigger_label: str, option_name: str) -> None:
        self.dialog().get_by_role("button", name=trigger_label).click()
        self.page.get_by_role("option", name=option_name, exact=True).click()

    def set_status(self, label: str) -> None:
        self._select_option("Change alert status", label)

    def assign(self, assignee_name: str) -> None:
        self._select_option("Assign alert", assignee_name)

    def _remediation_toggle(self) -> Locator:
        # The collapsible header's accessible name includes a caret glyph
        # ("Remediation▶"), so target the stable aria-controls attribute.
        return self.dialog().locator('button[aria-controls="section-remediation"]')

    def expand_remediation(self) -> None:
        toggle = self._remediation_toggle()
        if toggle.get_attribute("aria-expanded") != "true":
            toggle.click()

    def set_remediation_note(self, note: str) -> None:
        self.dialog().get_by_label("Remediation note").fill(note)

    def click_remediate(self) -> None:
        self.dialog().get_by_role("button", name="Remediate", exact=True).click()

    def add_comment(self, message: str) -> None:
        self.dialog().get_by_label("Comment message").fill(message)
        self.dialog().get_by_role("button", name="Post comment").click()

    def comment(self, text: str) -> Locator:
        return self.dialog().get_by_text(text)
