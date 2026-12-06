"""Tests for SQLite persistence, pause/resume/stop, SSE replay, and restart recovery."""

from __future__ import annotations

import unittest

from web_plan_studio.api.app import create_app
from web_plan_studio.database import StudioDatabase
from web_plan_studio.session_manager import SessionManager
from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioSessionRecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        self.csrf = self.client.post("/api/auth/bootstrap", json={"token": self.token}).json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def test_pause_resume_and_recovery_across_app_restart(self) -> None:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": "recovery-proj",
                "display_name": "Recovery App",
                "tier": "Standard",
                "privacy_mode": "local-only",
                "idea_summary": "Aplikasi pencatat inventaris barang gudang",
                "confirmed": True,
                "confirmation_phrase": "CREATE recovery-proj",
            },
        )
        session_id = r.json()["session"]["id"]

        services = self.app.state.services
        q = services.sessions.create_question(
            session_id,
            question_type="single_choice",
            prompt="Siapa yang mencatat stok?",
            topic="target_pengguna",
            options=[{"id": "staf", "label": "Staf Gudang"}],
        )
        self.client.post(
            f"/api/sessions/{session_id}/answers",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "question_id": q["id"],
                "answer_kind": "choice",
                "selected_options": ["Staf Gudang"],
                "free_text": "",
            },
        )

        # Pause & resume
        self.assertEqual(
            self.client.post(f"/api/sessions/{session_id}/pause", headers={"X-CSRF-Token": self.csrf}).json()["session"]["status"],
            "paused",
        )
        self.assertEqual(
            self.client.post(f"/api/sessions/{session_id}/resume", headers={"X-CSRF-Token": self.csrf}).json()["session"]["status"],
            "active",
        )

        # Simulate server restart by creating a brand new app pointing to same SQLite DB
        self.client.close()
        restarted_app = create_app(self.cfg, studio_token=self.token)
        restarted_services = restarted_app.state.services
        recovered_ctx = restarted_services.orchestrator.build_project_context_for_agent(session_id)
        self.assertEqual(len(recovered_ctx["answered_history"]), 1)
        self.assertEqual(recovered_ctx["answered_history"][0]["selected_options"], ["Staf Gudang"])

        # Event replay via SQLite list_events(after_id=...)
        events = restarted_services.sessions.list_events(session_id, after_id=0)
        self.assertGreaterEqual(len(events), 3)
        subset = restarted_services.sessions.list_events(session_id, after_id=events[0]["id"])
        self.assertEqual(len(subset), len(events) - 1)


if __name__ == "__main__":
    unittest.main()
