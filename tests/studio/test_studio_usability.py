"""Tests for Web Plan Studio usability upgrades: user.note visibility, tier scoring,
snapshot diff/restore, manual mode, answer editing, project meta, glossary, examples, and IDE guides."""

from __future__ import annotations

import unittest

from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioUsabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.csrf = res.json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def _create_project(self, slug: str = "toko-roti", tier: str = "Lite") -> tuple[dict, dict]:
        r = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": slug,
                "display_name": "Toko Roti",
                "tier": tier,
                "privacy_mode": "local-only",
                "idea_summary": "Katalog roti dengan kontak WhatsApp",
                "confirmed": True,
                "confirmation_phrase": f"CREATE {slug}",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        return data["project"], data["session"]

    def test_tier_recommendation_prioritizes_standard_over_lite_signals(self) -> None:
        # Contains BOTH 'katalog' (lite) and 'admin', 'login', 'stok' (standard) -> must recommend Standard!
        r = self.client.post(
            "/api/projects/recommend-tier",
            headers={"X-CSRF-Token": self.csrf},
            json={"idea_text": "Website katalog kue dengan halaman admin untuk login dan kelola stok"},
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        self.assertEqual(data["recommended_tier"], "Standard")
        self.assertTrue(any("Sinyal kebutuhan terdeteksi" in h for h in data["highlights"]))

    def test_user_notes_are_visible_in_agent_context_and_system_prompt(self) -> None:
        _, sess = self._create_project("catatan-agent")
        sess_id = sess["id"]
        services = self.app.state.services
        agent_tok = services.sessions.rotate_agent_token(sess_id)

        r_note = self.client.post(
            f"/api/sessions/{sess_id}/notes",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "message": "Tolong tambahkan nuansa warna hijau sage yang tenang.",
                "target_document": "06-visual-direction.md",
            },
        )
        self.assertEqual(r_note.status_code, 200, r_note.text)

        # Agent reads context via bridge tool -> must receive user_notes
        r_ctx = self.client.post(
            "/api/bridge/tools/get_project_context",
            headers={"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id},
            json={"include_global_context": False, "include_history": True},
        )
        self.assertEqual(r_ctx.status_code, 200, r_ctx.text)
        notes = r_ctx.json()["result"]["user_notes"]
        self.assertEqual(len(notes), 1)
        self.assertIn("hijau sage", notes[0]["message"])
        self.assertEqual(notes[0]["target_document"], "06-visual-direction.md")

        # System prompt must also surface user notes
        prompt = services.orchestrator.build_agent_system_prompt(sess_id)
        self.assertIn("hijau sage", prompt)

    def test_snapshot_diff_and_restore_preserves_safety(self) -> None:
        self._create_project("snap-proj")
        r_doc1 = self.client.get("/api/projects/snap-proj/documents/01-project-brief.md")
        self.assertEqual(r_doc1.status_code, 200)
        doc1 = r_doc1.json()
        orig_content = doc1["content"]

        # Edit #1 (creates snapshot 1)
        v1_content = orig_content + "\n\n## Catatan V1\nIsi versi pertama.\n"
        r_put1 = self.client.put(
            "/api/projects/snap-proj/documents/01-project-brief.md",
            headers={"X-CSRF-Token": self.csrf},
            json={"content": v1_content, "base_sha256": doc1["sha256"], "summary": "Versi 1"},
        )
        self.assertEqual(r_put1.status_code, 200, r_put1.text)
        sha1 = r_put1.json()["sha256"]

        # Edit #2 (creates snapshot 2)
        v2_content = orig_content + "\n\n## Catatan V2\nIsi versi kedua.\n"
        r_put2 = self.client.put(
            "/api/projects/snap-proj/documents/01-project-brief.md",
            headers={"X-CSRF-Token": self.csrf},
            json={"content": v2_content, "base_sha256": sha1, "summary": "Versi 2"},
        )
        self.assertEqual(r_put2.status_code, 200, r_put2.text)
        sha2 = r_put2.json()["sha256"]

        # Read history, find Versi 1 snapshot
        history = self.client.get("/api/projects/snap-proj/documents/01-project-brief.md").json()["history"]
        snap_v1 = next(h for h in history if h["summary"] == "Versi 1")

        # Diff endpoint
        r_diff = self.client.get(f"/api/projects/snap-proj/snapshots/{snap_v1['id']}")
        self.assertEqual(r_diff.status_code, 200, r_diff.text)
        self.assertTrue(r_diff.json()["has_diff"])
        self.assertIn("Isi versi pertama.", r_diff.json()["diff"])

        # Restore endpoint
        r_res = self.client.post(
            f"/api/projects/snap-proj/snapshots/{snap_v1['id']}/restore",
            headers={"X-CSRF-Token": self.csrf},
            json={"base_sha256": sha2, "summary": "Pulihkan ke Versi 1"},
        )
        self.assertEqual(r_res.status_code, 200, r_res.text)
        after_doc = self.client.get("/api/projects/snap-proj/documents/01-project-brief.md").json()
        self.assertIn("Isi versi pertama.", after_doc["content"])
        self.assertNotIn("Isi versi kedua.", after_doc["content"])
        self.assertEqual(after_doc["status"], "MENUNGGU PERSETUJUAN")

    def test_manual_mode_guided_flow_and_answer_correction(self) -> None:
        _, sess = self._create_project("mandiri-proj")
        sess_id = sess["id"]

        r_start = self.client.post(
            f"/api/sessions/{sess_id}/manual/start",
            headers={"X-CSRF-Token": self.csrf},
        )
        self.assertEqual(r_start.status_code, 200, r_start.text)
        q1 = r_start.json()["active_question"]
        self.assertIsNotNone(q1)
        self.assertEqual(q1["topic"], "ide_dan_tujuan")

        # Answer Q1 -> writes note into 01-project-brief.md and enqueues Q2 automatically
        r_ans = self.client.post(
            f"/api/sessions/{sess_id}/answers",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "question_id": q1["id"],
                "answer_kind": "choice",
                "selected_options": ["Memperkenalkan usaha & mengarahkan ke WhatsApp / kontak"],
                "free_text": "Target pelanggan sekitar Bandung",
            },
        )
        self.assertEqual(r_ans.status_code, 200, r_ans.text)
        self.assertIsNotNone(r_ans.json()["next_question"])
        self.assertEqual(r_ans.json()["next_question"]["topic"], "target_pengguna")

        brief = self.client.get("/api/projects/mandiri-proj/documents/01-project-brief.md").json()
        self.assertIn("Catatan Wawancara Mandiri", brief["content"])
        self.assertIn("Target pelanggan sekitar Bandung", brief["content"])

        # Edit Q1 answer
        r_upd = self.client.put(
            f"/api/sessions/{sess_id}/answers/{q1['id']}",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "selected_options": ["Memperkenalkan usaha & mengarahkan ke WhatsApp / kontak"],
                "free_text": "Target pelanggan seluruh Jawa Barat",
            },
        )
        self.assertEqual(r_upd.status_code, 200, r_upd.text)
        self.assertEqual(r_upd.json()["answer"]["free_text"], "Target pelanggan seluruh Jawa Barat")

    def test_project_meta_archive_rename_glossary_examples_and_ide_guides(self) -> None:
        _, sess = self._create_project("kelola-proj")

        # Rename & archive
        r_patch = self.client.patch(
            "/api/projects/kelola-proj",
            headers={"X-CSRF-Token": self.csrf},
            json={"display_name": "Toko Roti Baru", "status": "archived"},
        )
        self.assertEqual(r_patch.status_code, 200, r_patch.text)
        self.assertEqual(r_patch.json()["project"]["display_name"], "Toko Roti Baru")
        self.assertEqual(r_patch.json()["project"]["status"], "archived")

        # Connect mode returns ide_guides
        r_conn = self.client.post(
            "/api/agents/connect",
            headers={"X-CSRF-Token": self.csrf},
            json={"session_id": sess["id"], "agent_id": "mcp_generic"},
        )
        self.assertEqual(r_conn.status_code, 200, r_conn.text)
        guides = r_conn.json()["setup"]["ide_guides"]
        self.assertGreaterEqual(len(guides), 4)
        self.assertTrue(any(g["id"] == "cursor" for g in guides))

        # Review endpoint includes documents list
        r_rev = self.client.get("/api/projects/kelola-proj/review")
        self.assertEqual(r_rev.status_code, 200, r_rev.text)
        self.assertIn("documents", r_rev.json())
        self.assertGreaterEqual(len(r_rev.json()["documents"]), 8)

        # Glossary & Examples
        r_glos = self.client.get("/api/glossary")
        self.assertEqual(r_glos.status_code, 200)
        self.assertGreaterEqual(len(r_glos.json()["items"]), 10)

        r_ex = self.client.get("/api/examples")
        self.assertEqual(r_ex.status_code, 200)
        examples = r_ex.json()["examples"]
        self.assertTrue(any(e["slug"] == "kopi-senja" for e in examples))

        r_ex_doc = self.client.get("/api/examples/kopi-senja/01-project-brief.md")
        self.assertEqual(r_ex_doc.status_code, 200)
        self.assertIn("Kopi Senja", r_ex_doc.json()["content"])

        # Traversal on examples must be blocked
        r_bad = self.client.get("/api/examples/kopi-senja/..%2F..%2FREADME.md")
        self.assertIn(r_bad.status_code, (400, 403, 404))


if __name__ == "__main__":
    unittest.main()
