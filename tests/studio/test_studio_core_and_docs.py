"""Tests for CoreAdapter, DocumentEngine, template preservation, and lifecycle sync."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from web_plan_lifecycle import inspect_lifecycle  # noqa: E402
from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioCoreAndDocsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.csrf = res.json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def test_project_init_uses_core_and_preserves_master_template(self) -> None:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": "kedai-kita",
                "display_name": "Kedai Kita",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Website katalog menu kopi dan tombol WhatsApp",
                "confirmed": True,
                "confirmation_phrase": "CREATE kedai-kita",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        proj_dir = self.cfg.workspace_root / "kedai-kita"
        meta = json.loads((proj_dir / ".web-plan.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["schema_version"], 2)
        self.assertEqual(meta["tier"], "Lite")
        self.assertNotIn("approval", meta)
        # Studio DB is NOT stored inside projects/<slug>
        self.assertFalse((proj_dir / "studio.sqlite3").exists())

    def test_agent_cannot_self_approve_document_but_human_can(self) -> None:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": "approval-gate",
                "display_name": "Approval Gate",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Portofolio fotografer",
                "confirmed": True,
                "confirmation_phrase": "CREATE approval-gate",
            },
        )
        sess_id = r.json()["session"]["id"]
        services = self.app.state.services
        agent_tok = services.sessions.rotate_agent_token(sess_id)

        # Agent tries passing DISETUJUI to update_project_document -> rejected by schema/policy
        r_agent = self.client.post(
            "/api/bridge/tools/update_project_document",
            headers={"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id},
            json={
                "relative_path": "01-project-brief.md",
                "content": "# 01\n- **Status:** `DISETUJUI`\n",
                "status": "DISETUJUI",
            },
        )
        self.assertEqual(r_agent.status_code, 400)

        # Agent writes valid MENUNGGU PERSETUJUAN draft
        r_draft = self.client.post(
            "/api/bridge/tools/update_project_document",
            headers={"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id},
            json={
                "relative_path": "01-project-brief.md",
                "content": "# 01 — Project Brief\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `-`\n\nIsi lengkap.\n",
                "status": "MENUNGGU PERSETUJUAN",
                "summary": "Draf brief",
            },
        )
        self.assertEqual(r_draft.status_code, 200, r_draft.text)
        sha = r_draft.json()["result"]["sha256"]

        # Human explicitly approves document
        r_approve = self.client.post(
            "/api/projects/approval-gate/documents/01-project-brief.md/approve",
            headers={"X-CSRF-Token": self.csrf},
            json={"approved_by": "Budi", "expected_sha256": sha},
        )
        self.assertEqual(r_approve.status_code, 200, r_approve.text)
        self.assertEqual(r_approve.json()["status"], "DISETUJUI")
        progress_md = (self.cfg.workspace_root / "approval-gate" / "progress" / "PROGRESS.md").read_text(encoding="utf-8")
        self.assertIn("| 01 | `01-project-brief.md` | Ya | `DISETUJUI` |", progress_md)

    def test_decision_proposal_and_human_approval_writes_valid_lifecycle(self) -> None:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": "lifecycle-proj",
                "display_name": "Lifecycle Test",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Landing page studio arsitektur",
                "confirmed": True,
                "confirmation_phrase": "CREATE lifecycle-proj",
            },
        )
        sess_id = r.json()["session"]["id"]
        services = self.app.state.services
        agent_tok = services.sessions.rotate_agent_token(sess_id)

        r_save = self.client.post(
            "/api/bridge/tools/save_project_decision",
            headers={"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id},
            json={
                "topic": "Skala Proyek",
                "proposal": "Gunakan Paket Lite",
                "rationale": "Web statis tanpa login",
                "affected_documents": ["01-project-brief.md"],
            },
        )
        self.assertEqual(r_save.status_code, 200, r_save.text)
        dec_id = r_save.json()["result"]["decision_id"]

        # Before human approval, lifecycle has unresolved DECISION-OPEN
        proj_dir = self.cfg.workspace_root / "lifecycle-proj"
        lc_before = inspect_lifecycle(proj_dir, "Lite")
        self.assertEqual(lc_before.state, "NEEDS_REVIEW")

        # Human explicitly approves decision
        r_rev = self.client.post(
            f"/api/projects/lifecycle-proj/decisions/{dec_id}/review",
            headers={"X-CSRF-Token": self.csrf},
            json={"action": "approve", "approved_by": "Siti", "note": "Setuju"},
        )
        self.assertEqual(r_rev.status_code, 200, r_rev.text)
        lc_after = inspect_lifecycle(proj_dir, "Lite")
        self.assertEqual(lc_after.state, "CLEAR")
        self.assertEqual(lc_after.decisions["DEC-001"], "APPROVED")


if __name__ == "__main__":
    unittest.main()
