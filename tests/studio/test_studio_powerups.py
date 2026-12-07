"""Tests for Web Plan Studio v2 power-ups: Change Requests, Tier Upgrade/Downgrade,
Proposal HTML export, Web Bridge Copy-Paste, MCP diagnostics/logs, and Codex/Gemini launch capabilities."""

from __future__ import annotations

import json
import unittest

from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioPowerupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.csrf = res.json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def _create_project(self, slug: str = "power-proj", tier: str = "Lite") -> tuple[dict, dict]:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": slug,
                "display_name": "Proyek Power",
                "tier": tier,
                "privacy_mode": "local-only",
                "idea_summary": "Website katalog kue lokal",
                "confirmed": True,
                "confirmation_phrase": f"CREATE {slug}",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        return data["project"], data["session"]

    def test_change_request_create_list_and_valid_transitions(self) -> None:
        self._create_project("cr-proj", tier="Standard")

        r_create = self.client.post(
            "/api/projects/cr-proj/changes",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "summary": "Tambah filter kategori produk",
                "source_files": ["02-product-requirements.md"],
                "reason": "Katalog mulai melebihi 30 item",
            },
        )
        self.assertEqual(r_create.status_code, 200, r_create.text)
        cid = r_create.json()["change_id"]
        self.assertTrue(cid.startswith("CR-"))

        # Illegal jump PROPOSED -> APPLIED must be rejected
        r_bad = self.client.post(
            f"/api/projects/cr-proj/changes/{cid}/transition",
            headers={"X-CSRF-Token": self.csrf},
            json={"to_state": "APPLIED", "reason": "Langsung loncat"},
        )
        self.assertEqual(r_bad.status_code, 400)

        # Valid transitions: PROPOSED -> UNDER_REVIEW -> APPROVED -> APPLIED
        for nxt in ("UNDER_REVIEW", "APPROVED", "APPLIED"):
            r_tr = self.client.post(
                f"/api/projects/cr-proj/changes/{cid}/transition",
                headers={"X-CSRF-Token": self.csrf},
                json={"to_state": nxt, "reason": f"Bukti untuk {nxt}"},
            )
            self.assertEqual(r_tr.status_code, 200, r_tr.text)

        listing = self.client.get("/api/projects/cr-proj/changes").json()
        self.assertEqual(len(listing["changes"]), 1)
        self.assertEqual(listing["changes"][0]["current_state"], "APPLIED")
        self.assertIn("CLOSED", listing["changes"][0]["allowed_transitions"])

    def test_tier_upgrade_preview_and_apply_preserves_content(self) -> None:
        self._create_project("tier-up", tier="Lite")

        # Write custom content in 01-project-brief.md to verify preservation
        brief = self.client.get("/api/projects/tier-up/documents/01-project-brief.md").json()
        r_put = self.client.put(
            "/api/projects/tier-up/documents/01-project-brief.md",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "content": brief["content"] + "\nCatatan penting milik pengguna.\n",
                "base_sha256": brief["sha256"],
                "summary": "Custom note",
            },
        )
        self.assertEqual(r_put.status_code, 200)

        # Preview upgrade Lite -> Standard
        r_prev = self.client.post(
            "/api/projects/tier-up/tier/preview",
            headers={"X-CSRF-Token": self.csrf},
            json={"new_tier": "Standard"},
        )
        self.assertEqual(r_prev.status_code, 200, r_prev.text)
        prev = r_prev.json()
        self.assertIn("10-database-schema.md", prev["activated_documents"])

        # Reject wrong confirmation phrase
        r_wrong = self.client.post(
            "/api/projects/tier-up/tier",
            headers={"X-CSRF-Token": self.csrf},
            json={"new_tier": "Standard", "confirmed": True, "confirmation_phrase": "WRONG"},
        )
        self.assertEqual(r_wrong.status_code, 400)

        # Apply upgrade
        r_apply = self.client.post(
            "/api/projects/tier-up/tier",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "new_tier": "Standard",
                "confirmed": True,
                "confirmation_phrase": prev["confirmation_phrase"],
            },
        )
        self.assertEqual(r_apply.status_code, 200, r_apply.text)
        self.assertEqual(r_apply.json()["project"]["tier"], "Standard")

        # Verify .web-plan.json updated & user content preserved
        proj_dir = self.cfg.workspace_root / "tier-up"
        meta = json.loads((proj_dir / ".web-plan.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["tier"], "Standard")
        brief_after = self.client.get("/api/projects/tier-up/documents/01-project-brief.md").json()
        self.assertIn("Catatan penting milik pengguna.", brief_after["content"])
        db_doc = self.client.get("/api/projects/tier-up/documents/10-database-schema.md").json()
        self.assertEqual(db_doc["status"], "BELUM DIISI")

    def test_stakeholder_proposal_html_export(self) -> None:
        self._create_project("prop-proj", tier="Lite")
        r = self.client.get("/api/projects/prop-proj/export/proposal")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers.get("content-type", ""))
        self.assertIn("Proyek Power", r.text)
        self.assertIn("window.print()", r.text)
        self.assertIn("01-project-brief.md", r.text)

    def test_web_bridge_copy_paste_prompt_and_import(self) -> None:
        _, sess = self._create_project("web-bridge", tier="Lite")
        sess_id = sess["id"]

        r_prompt = self.client.get(f"/api/sessions/{sess_id}/web-bridge/prompt")
        self.assertEqual(r_prompt.status_code, 200, r_prompt.text)
        self.assertIn("<<<DOC:01-project-brief.md>>>", r_prompt.json()["prompt"])

        raw_ai_reply = (
            "Berikut draf dokumen untuk proyek Anda:\n\n"
            "<<<DOC:01-project-brief.md>>>\n"
            "# 01 — Project Brief\n"
            "- **Status:** `MENUNGGU PERSETUJUAN`\n"
            "- **Tier:** Wajib\n\n"
            "## Ringkasan\nWebsite toko kue lokal dengan katalog dan tombol WhatsApp.\n"
            "<<<END_DOC>>>\n"
        )

        # Preview only (apply=False)
        r_prev = self.client.post(
            f"/api/sessions/{sess_id}/web-bridge/import",
            headers={"X-CSRF-Token": self.csrf},
            json={"raw_response": raw_ai_reply, "apply": False},
        )
        self.assertEqual(r_prev.status_code, 200, r_prev.text)
        self.assertEqual(r_prev.json()["detected_count"], 1)
        self.assertEqual(r_prev.json()["saved_count"], 0)

        # Apply import (apply=True) -> saves as MENUNGGU PERSETUJUAN (never DISETUJUI)
        r_imp = self.client.post(
            f"/api/sessions/{sess_id}/web-bridge/import",
            headers={"X-CSRF-Token": self.csrf},
            json={"raw_response": raw_ai_reply, "apply": True},
        )
        self.assertEqual(r_imp.status_code, 200, r_imp.text)
        self.assertEqual(r_imp.json()["saved_count"], 1)
        doc = self.client.get("/api/projects/web-bridge/documents/01-project-brief.md").json()
        self.assertEqual(doc["status"], "MENUNGGU PERSETUJUAN")
        self.assertIn("Website toko kue lokal", doc["content"])

    def test_mcp_config_preview_bridge_diagnostics_and_live_logs(self) -> None:
        _, sess = self._create_project("diag-proj", tier="Lite")
        sess_id = sess["id"]

        # Preview writing .mcp.json (confirmed=False must NOT write to disk)
        r_prev = self.client.post(
            "/api/agents/mcp-config/write",
            headers={"X-CSRF-Token": self.csrf},
            json={"session_id": sess_id, "target": "mcp_json", "transport": "http", "confirmed": False},
        )
        self.assertEqual(r_prev.status_code, 200, r_prev.text)
        self.assertFalse(r_prev.json()["written"])
        self.assertIn("<SESSION_AGENT_TOKEN>", r_prev.json()["preview_json"])

        # Test bridge diagnostics
        r_diag = self.client.post(
            f"/api/agents/test-bridge/{sess_id}",
            headers={"X-CSRF-Token": self.csrf},
        )
        self.assertEqual(r_diag.status_code, 200, r_diag.text)
        self.assertTrue(r_diag.json()["ok"])
        self.assertEqual(r_diag.json()["tool_count"], 10)

        # Make a real MCP bridge tool call and verify it appears in /api/agents/mcp-logs
        services = self.app.state.services
        agent_tok = services.sessions.rotate_agent_token(sess_id)
        r_call = self.client.post(
            "/api/bridge/tools/get_document_status",
            headers={"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id},
            json={},
        )
        self.assertEqual(r_call.status_code, 200, r_call.text)

        r_logs = self.client.get(f"/api/agents/mcp-logs/{sess_id}")
        self.assertEqual(r_logs.status_code, 200, r_logs.text)
        calls = r_logs.json()["calls"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["tool"], "get_document_status")
        self.assertTrue(calls[0]["ok"])

        # Verify Codex & Gemini CLI adapters expose supports_launch=True
        agents = {a["agent_id"]: a for a in self.client.get("/api/agents").json()["agents"]}
        self.assertTrue(agents["codex_cli"]["capabilities"]["supports_launch"])
        self.assertTrue(agents["gemini_cli"]["capabilities"]["supports_launch"])


if __name__ == "__main__":
    unittest.main()
