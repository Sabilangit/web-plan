"""Functional and security tests for 00-global-context/ interactive editor API."""

from __future__ import annotations

import unittest

from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioGlobalContextTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def _auth_browser(self) -> str:
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.assertEqual(res.status_code, 200)
        return res.json()["csrf_token"]

    def test_list_and_update_global_context_markdown_checkboxes_and_fields(self) -> None:
        csrf = self._auth_browser()

        initial = self.client.get("/api/global-context")
        self.assertEqual(initial.status_code, 200, initial.text)
        body = initial.json()
        self.assertEqual(body["editable_total"], 3)
        self.assertEqual(body["configured_count"], 0)

        working = next(i for i in body["items"] if i["filename"] == "01-working-preferences.md")
        first_cb = working["sections"][0]["checkboxes"][0]
        last_section = working["sections"][-1]
        note_field = last_section["fields"][0]

        saved = self.client.put(
            "/api/global-context/01-working-preferences.md",
            headers={"X-CSRF-Token": csrf},
            json={
                "checkboxes": [{"line": first_cb["line"], "checked": True, "other_value": ""}],
                "fields": [{"line": note_field["line"], "value": "Hindari istilah teknis yang rumit"}],
                "mark_configured": True,
            },
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        updated_item = saved.json()["item"]
        self.assertTrue(updated_item["configured"])
        self.assertEqual(updated_item["status"], "DISETUJUI")
        self.assertEqual(updated_item["checked_count"], 1)

        # Verify physical Markdown on disk was updated cleanly
        disk_md = (self.cfg.global_context_root / "01-working-preferences.md").read_text(encoding="utf-8")
        self.assertIn("**Status:** `DISETUJUI`", disk_md)
        self.assertIn("- [x] Baru pertama kali", disk_md)
        self.assertIn("Jawaban: Hindari istilah teknis yang rumit", disk_md)

        # Verify orchestrator sees configured global context immediately
        gc_ctx = self.app.state.services.orchestrator.read_global_context()
        wp_ctx = next(f for f in gc_ctx["files"] if f["filename"] == "01-working-preferences.md")
        self.assertTrue(wp_ctx["configured"])

        # Re-listing reports 1/3 configured
        after = self.client.get("/api/global-context").json()
        self.assertEqual(after["configured_count"], 1)

    def test_rejects_readonly_guide_traversal_and_secrets(self) -> None:
        csrf = self._auth_browser()

        # Read-only reference guide rejected
        ro = self.client.put(
            "/api/global-context/03-design-reference-guide.md",
            headers={"X-CSRF-Token": csrf},
            json={"checkboxes": [], "fields": []},
        )
        self.assertEqual(ro.status_code, 400)

        # Unknown file rejected
        bad = self.client.put(
            "/api/global-context/evil.md",
            headers={"X-CSRF-Token": csrf},
            json={"checkboxes": [], "fields": []},
        )
        self.assertEqual(bad.status_code, 400)

        # Secret value rejected
        working = next(
            i
            for i in self.client.get("/api/global-context").json()["items"]
            if i["filename"] == "01-working-preferences.md"
        )
        note_field = working["sections"][-1]["fields"][0]
        secret_res = self.client.put(
            "/api/global-context/01-working-preferences.md",
            headers={"X-CSRF-Token": csrf},
            json={
                "fields": [
                    {
                        "line": note_field["line"],
                        "value": "ghp_1234567890abcdefghijklmnopqrstuvwxyz1234",
                    }
                ],
            },
        )
        self.assertEqual(secret_res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
