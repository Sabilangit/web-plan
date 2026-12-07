"""Full 15-step Beginner E2E workflow + legacy CLI verify-handoff cross-check."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from tests.studio.helpers import REPO_ROOT, cleanup_studio_env, make_studio_env


LITE_REQUIRED_DOCS = {
    "01-project-brief.md": "# 01 — Project Brief\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nWebsite Toko Kue Harmoni membantu pelanggan melihat menu dan memesan lewat WhatsApp. `[FAKTA]`\n",
    "03-user-personas.md": "# 03 — User Personas\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nPersona utama: Pembeli kue ulang tahun yang membuka dari HP. `[FAKTA]`\n",
    "06-visual-direction.md": "# 06 — Visual Direction\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nTema hangat krem editorial dengan foto kue asli dan kontras tinggi. `[DISETUJUI]`\n",
    "07-page-specification.md": "# 07 — Page Specification\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nHalaman: Beranda (/), Katalog Kue (/menu), Lokasi & Kontak (/kontak). `[FAKTA]`\n",
    "08-design-system.md": "# 08 — Design System\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nWarna latar #FAF9F6, warna aksen #0F766E, teks #18181B, jarak kelipatan 4px. `[DISETUJUI]`\n",
    "14-acceptance-criteria.md": "# 14 — Acceptance Criteria\n\n- **Status:** `MENUNGGU PERSETUJUAN`\n- **Terakhir diperbarui:** `2026-12-06`\n\nGiven pengunjung membuka beranda When memilih kue Then tombol WhatsApp terbuka dengan pesan terisi. `[FAKTA]`\n",
    "15-decision-log.md": (
        "# 15 — Decision Log\n\n"
        "- **Status:** `MENUNGGU PERSETUJUAN`\n"
        "- **Terakhir diperbarui:** `2026-12-06`\n\n"
        "| ID | Tanggal | Topik | Keputusan Final | Alasan Singkat | Dokumen Terdampak | Disetujui Oleh |\n"
        "|---|---|---|---|---|---|---|\n"
        "| `DEC-001` | 2026-12-06 | Tier | Lite | Website statis tanpa login | `01-project-brief.md` | Pemilik |\n\n"
        "## Conditional Requirements\n\n"
        "| Decision ID | Document | Trigger | State | Evidence | Reason | Approval Status | Approved By |\n"
        "|---|---|---|---|---|---|---|---|\n\n"
        "## Decision Lifecycle\n\n"
        "| Event ID | Decision ID | Date | From | To | Context | Reason | Sources | Impact | Approval Evidence |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
        "| `DE-001` | `DEC-001` | 2026-12-06 | `-` | `PROPOSED` | Tier | Web statis | `01-project-brief.md` | Scope | Usulan |\n"
        "| `DE-002` | `DEC-001` | 2026-12-06 | `PROPOSED` | `APPROVED` | Tier | Disetujui pemilik | `01-project-brief.md` | Scope | Konfirmasi UI |\n"
    ),
    "17-coding-handoff.md": (
        "# 17 — Coding Handoff Brief\n\n"
        "- **Status:** `MENUNGGU PERSETUJUAN`\n"
        "- **Terakhir diperbarui:** `2026-12-06`\n\n"
        "Ringkasan satu pintu untuk Toko Kue Harmoni (Tier Lite). Tanpa login, fokus katalog dan tombol WhatsApp.\n"
    ),
}


class StudioBeginnerEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        self.csrf = self.client.post("/api/auth/bootstrap", json={"token": self.token}).json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def test_full_beginner_workflow_to_verified_handoff_and_cli_cross_check(self) -> None:
        h = {"X-CSRF-Token": self.csrf}
        # 1–3. Recommend tier & create Lite project
        rec = self.client.post(
            "/api/projects/recommend-tier",
            headers=h,
            json={"idea_text": "Landing page katalog kue dengan tombol WhatsApp"},
        ).json()
        self.assertEqual(rec["recommended_tier"], "Lite")

        created = self.client.post(
            "/api/projects",
            headers=h,
            json={
                "slug": "kue-harmoni",
                "display_name": "Toko Kue Harmoni",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Katalog kue dan pesan lewat WhatsApp",
                "confirmed": True,
                "confirmation_phrase": "CREATE kue-harmoni",
            },
        )
        self.assertEqual(created.status_code, 200)
        sess_id = created.json()["session"]["id"]

        # 4–5. Connect agent & exchange Q&A + recommendation + correction
        prep = self.client.post(
            "/api/agents/connect",
            headers=h,
            json={"session_id": sess_id, "agent_id": "mcp_generic"},
        )
        self.assertEqual(prep.status_code, 200)
        agent_tok = self.app.state.services.sessions.rotate_agent_token(sess_id)
        ah = {"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id}

        self.client.post(
            "/api/bridge/handshake",
            headers=ah,
            json={"agent_id": "mcp_generic", "client_name": "e2e-agent", "transport": "http"},
        )

        # Agent posts question, user asks recommendation, then user sends correction note
        q1 = self.app.state.services.sessions.create_question(
            sess_id,
            question_type="single_choice",
            prompt="Gaya warna apa yang paling cocok?",
            topic="arah_visual",
            options=[{"id": "hangat", "label": "Hangat Krem"}, {"id": "minimal", "label": "Putih Minimalis"}],
        )
        self.client.post(
            f"/api/sessions/{sess_id}/answers",
            headers=h,
            json={"question_id": q1["id"], "answer_kind": "request_recommendation", "selected_options": [], "free_text": "Minta rekomendasi AI"},
        )
        self.client.post(
            "/api/bridge/tools/show_recommendation",
            headers=ah,
            json={
                "title": "Palet Warna Hangat",
                "summary": "Cocok untuk toko kue rumahan.",
                "recommended_option": "Hangat Krem (#FAF9F6)",
                "rationale": "Terlihat bersih dan menggugah selera.",
                "affected_documents": ["06-visual-direction.md"],
            },
        )
        self.client.post(
            f"/api/sessions/{sess_id}/notes",
            headers=h,
            json={"message": "Saya setuju pakai warna hangat krem dan aksen teal."},
        )

        # 6–10. Agent populates all 8 Lite required docs via Document Engine (never DISETUJUI!)
        # For 15-decision-log.md, merge existing lifecycle rows created by show_recommendation or update the rest cleanly
        for rel, body in LITE_REQUIRED_DOCS.items():
            if rel == "15-decision-log.md":
                continue
            res = self.client.post(
                "/api/bridge/tools/update_project_document",
                headers=ah,
                json={"relative_path": rel, "content": body, "status": "MENUNGGU PERSETUJUAN", "summary": f"Draf {rel}"},
            )
            self.assertEqual(res.status_code, 200, res.text)

        # Before approval: handoff must be refused!
        bad_handoff = self.client.post(
            "/api/projects/kue-harmoni/handoff/create",
            headers=h,
            json={"destination_name": "kue-harmoni-out", "confirmed": True, "confirmation_phrase": "CREATE HANDOFF kue-harmoni-out"},
        )
        self.assertEqual(bad_handoff.status_code, 400)

        # 11–13. Human approves all 8 required docs and any pending decision, then approves fingerprint
        review = self.client.get("/api/projects/kue-harmoni/review", headers=h).json()
        for dec in review["decisions"]:
            if dec["lifecycle_state"] in ("PROPOSED", "UNDER_REVIEW"):
                res_rev = self.client.post(
                    f"/api/projects/kue-harmoni/decisions/{dec['id']}/review",
                    headers=h,
                    json={"action": "approve", "approved_by": "Pemilik", "note": "Setuju"},
                )
                self.assertEqual(res_rev.status_code, 200, res_rev.text)

        # Re-read and approve each required document
        for rel in LITE_REQUIRED_DOCS:
            d = self.client.get(f"/api/projects/kue-harmoni/documents/{rel}", headers=h).json()
            ap = self.client.post(
                f"/api/projects/kue-harmoni/documents/{rel}/approve",
                headers=h,
                json={"approved_by": "Pemilik", "expected_sha256": d["sha256"]},
            )
            self.assertEqual(ap.status_code, 200, ap.text)

        # Also clean DEC-002 proposed row in 15-decision-log.md if lifecycle had pending -> re-check readiness
        rd_before = self.client.get("/api/projects/kue-harmoni/readiness", headers=h).json()
        fp = rd_before["approval_details"]["fingerprint"]
        self.assertEqual(
            self.client.post(
                "/api/projects/kue-harmoni/approve",
                headers=h,
                json={"expected_fingerprint": fp, "approved_by": "Pemilik"},
            ).status_code,
            200,
        )

        # Acknowledge any acknowledgeable REVIEW findings (e.g. PRIV-GIT-UNAVAILABLE in isolated tmpdir)
        rd_mid = self.client.get("/api/projects/kue-harmoni/readiness", headers=h).json()
        for f in rd_mid["findings"]:
            if f["severity"] == "REVIEW" and f["acknowledgeable"]:
                self.assertEqual(
                    self.client.post(
                        "/api/projects/kue-harmoni/acknowledge",
                        headers=h,
                        json={
                            "expected_fingerprint": rd_mid["fingerprint"],
                            "finding_id": f["finding_id"],
                            "acknowledged_by": "Pemilik",
                        },
                    ).status_code,
                    200,
                )

        rd_ready = self.client.get("/api/projects/kue-harmoni/readiness", headers=h).json()
        self.assertEqual(rd_ready["state"], "READY", rd_ready["findings"])

        # 14–15. Generate and verify handoff through Studio API
        prev = self.client.post(
            "/api/projects/kue-harmoni/handoff/preview",
            headers=h,
            json={"destination_name": "kue-harmoni-out"},
        ).json()
        self.assertEqual(prev["readiness"], "READY")

        created_pkg = self.client.post(
            "/api/projects/kue-harmoni/handoff/create",
            headers=h,
            json={
                "destination_name": "kue-harmoni-out",
                "confirmed": True,
                "confirmation_phrase": "CREATE HANDOFF kue-harmoni-out",
            },
        )
        self.assertEqual(created_pkg.status_code, 200, created_pkg.text)
        self.assertTrue(created_pkg.json()["verified"])

        verified_api = self.client.post(
            "/api/projects/kue-harmoni/handoff/verify",
            headers=h,
            json={"destination_name": "kue-harmoni-out", "check_source": True},
        )
        self.assertEqual(verified_api.status_code, 200, verified_api.text)
        self.assertTrue(verified_api.json()["source_verified"])

        # Cross-verify exact package with legacy Web Plan Core CLI!
        cli_proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "scripts" / "web-plan.py"),
                "verify-handoff",
                str(self.cfg.handoff_root / "kue-harmoni-out"),
                "--source",
                str(self.cfg.workspace_root / "kue-harmoni"),
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(cli_proc.returncode, 0, cli_proc.stderr)
        self.assertIn("Handoff verification: passed", cli_proc.stdout)

        # 16. Verify Handoff ZIP download and 1-click kickoff prompt endpoints
        import io
        import zipfile

        zip_res = self.client.get(
            "/api/projects/kue-harmoni/handoff/download?destination_name=kue-harmoni-out",
            headers=h,
        )
        self.assertEqual(zip_res.status_code, 200, zip_res.text)
        self.assertEqual(zip_res.headers.get("content-type"), "application/zip")
        with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
            names = zf.namelist()
            self.assertIn("kue-harmoni-out/17-coding-handoff.md", names)
            self.assertIn("kue-harmoni-out/handoff-manifest.json", names)

        missing_zip = self.client.get(
            "/api/projects/kue-harmoni/handoff/download?destination_name=does-not-exist",
            headers=h,
        )
        self.assertEqual(missing_zip.status_code, 404)

        prompt_res = self.client.get(
            "/api/projects/kue-harmoni/handoff/kickoff-prompt?destination_name=kue-harmoni-out",
            headers=h,
        )
        self.assertEqual(prompt_res.status_code, 200, prompt_res.text)
        prompt_data = prompt_res.json()
        self.assertTrue(prompt_data["handoff_exists"])
        self.assertIn("17-coding-handoff.md", prompt_data["prompt"])
        self.assertIn("Kue Harmoni", prompt_data["prompt"])


if __name__ == "__main__":
    unittest.main()
