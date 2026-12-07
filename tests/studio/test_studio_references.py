"""Functional and security tests for visual references upload, preview, deletion, and AI context."""

from __future__ import annotations

import unittest

from tests.studio.helpers import cleanup_studio_env, make_studio_env

# Minimal valid 1x1 transparent PNG bytes
MINIMAL_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)
MINIMAL_PDF = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF\n"


class StudioReferencesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def _auth_browser(self) -> str:
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.assertEqual(res.status_code, 200)
        return res.json()["csrf_token"]

    def _create_project(self, csrf: str, slug: str = "ref-proj") -> tuple[str, str]:
        res = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": csrf},
            json={
                "slug": slug,
                "display_name": "Referensi Demo",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Website studio desain",
                "confirmed": True,
                "confirmation_phrase": f"CREATE {slug}",
            },
        )
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["project"]["slug"], res.json()["session"]["id"]

    def test_upload_list_preview_and_delete_global_references(self) -> None:
        csrf = self._auth_browser()
        # Keep a README.md inside references root to ensure it is never listed or deleted
        readme = self.cfg.references_root / "README.md"
        readme.write_text("# Folder Referensi\n", encoding="utf-8")

        # Upload PNG with custom label
        up1 = self.client.post(
            "/api/references/upload?scope=global",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Type": "image/png",
                "X-Reference-Filename": "screenshot.png",
                "X-Reference-Label": "Inspirasi Homepage",
            },
            content=MINIMAL_PNG,
        )
        self.assertEqual(up1.status_code, 200, up1.text)
        item1 = up1.json()["item"]
        self.assertEqual(item1["filename"], "inspirasi-homepage.png")
        self.assertEqual(item1["relative_path"], "references/inspirasi-homepage.png")
        self.assertTrue((self.cfg.references_root / "inspirasi-homepage.png").is_file())

        # Uploading again with the same name auto-deduplicates instead of overwriting
        up2 = self.client.post(
            "/api/references/upload?scope=global",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Type": "image/png",
                "X-Reference-Filename": "inspirasi-homepage.png",
            },
            content=MINIMAL_PNG,
        )
        self.assertEqual(up2.status_code, 200)
        self.assertEqual(up2.json()["item"]["filename"], "inspirasi-homepage-2.png")

        # Upload PDF
        up_pdf = self.client.post(
            "/api/references/upload?scope=global",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Type": "application/pdf",
                "X-Reference-Filename": "brand-guide.pdf",
            },
            content=MINIMAL_PDF,
        )
        self.assertEqual(up_pdf.status_code, 200)
        self.assertFalse(up_pdf.json()["item"]["is_image"])

        # List ignores README.md
        listing = self.client.get("/api/references?scope=global")
        self.assertEqual(listing.status_code, 200)
        names = [i["filename"] for i in listing.json()["items"]]
        self.assertIn("inspirasi-homepage.png", names)
        self.assertIn("inspirasi-homepage-2.png", names)
        self.assertIn("brand-guide.pdf", names)
        self.assertNotIn("README.md", names)

        # Preview image returns exact bytes with nosniff header
        preview = self.client.get(item1["preview_url"])
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.content, MINIMAL_PNG)
        self.assertEqual(preview.headers.get("x-content-type-options"), "nosniff")

        # Delete removes file cleanly
        deleted = self.client.delete(
            "/api/references/file/global/inspirasi-homepage.png",
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse((self.cfg.references_root / "inspirasi-homepage.png").exists())

        # Deleting README.md is refused
        del_readme = self.client.delete(
            "/api/references/file/global/README.md",
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(del_readme.status_code, 400)
        self.assertTrue(readme.is_file())

    def test_project_scoped_references_and_ai_context_visibility(self) -> None:
        csrf = self._auth_browser()
        slug, session_id = self._create_project(csrf, slug="toko-kopi")

        up_global = self.client.post(
            "/api/references/upload?scope=global",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Type": "image/png",
                "X-Reference-Filename": "palet-global.png",
            },
            content=MINIMAL_PNG,
        )
        self.assertEqual(up_global.status_code, 200)

        up_proj = self.client.post(
            f"/api/references/upload?scope=project&project_slug={slug}",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Type": "image/png",
                "X-Reference-Filename": "menu-kopi.png",
            },
            content=MINIMAL_PNG,
        )
        self.assertEqual(up_proj.status_code, 200, up_proj.text)
        self.assertEqual(up_proj.json()["item"]["relative_path"], f"projects/{slug}/references/menu-kopi.png")
        self.assertTrue((self.cfg.workspace_root / slug / "references" / "menu-kopi.png").is_file())

        # Save per-image notes for both global and project references
        note_res = self.client.put(
            "/api/references/file/global/palet-global.png/note",
            headers={"X-CSRF-Token": csrf},
            json={
                "liked": "Warna krem hangat dan tombol kontras",
                "avoid": "Animasi terlalu ramai",
                "notes": "Cocok untuk bagian hero",
            },
        )
        self.assertEqual(note_res.status_code, 200, note_res.text)
        self.assertEqual(note_res.json()["note"]["liked"], "Warna krem hangat dan tombol kontras")

        # Secret inside note is rejected
        bad_note = self.client.put(
            "/api/references/file/global/palet-global.png/note",
            headers={"X-CSRF-Token": csrf},
            json={"liked": "ghp_1234567890abcdefghijklmnopqrstuvwxyz1234"},
        )
        self.assertEqual(bad_note.status_code, 400)

        # Verify AI orchestrator context & system prompt expose both global and project references + notes
        services = self.app.state.services
        ctx = services.orchestrator.build_project_context_for_agent(session_id)
        self.assertIn("references/palet-global.png", ctx["references"]["global_files"])
        self.assertIn(f"projects/{slug}/references/menu-kopi.png", ctx["references"]["project_files"])

        sys_prompt = services.orchestrator.build_agent_system_prompt(session_id)
        self.assertIn("references/palet-global.png", sys_prompt)
        self.assertIn("Warna krem hangat dan tombol kontras", sys_prompt)
        self.assertIn("Animasi terlalu ramai", sys_prompt)
        self.assertIn(f"projects/{slug}/references/menu-kopi.png", sys_prompt)

    def test_rejects_unsafe_extensions_spoofed_magic_bytes_and_traversal(self) -> None:
        csrf = self._auth_browser()

        # Disallowed SVG/HTML/EXE rejected
        for bad_name, payload in [
            ("xss.svg", b"<svg onload=alert(1)></svg>"),
            ("evil.html", b"<html><script>alert(1)</script></html>"),
            ("malware.exe", b"MZ\x90\x00"),
        ]:
            res = self.client.post(
                "/api/references/upload?scope=global",
                headers={
                    "X-CSRF-Token": csrf,
                    "X-Reference-Filename": bad_name,
                },
                content=payload,
            )
            self.assertEqual(res.status_code, 400, f"Expected 400 for {bad_name}")

        # Spoofed .png with HTML content rejected by magic-byte check
        spoof = self.client.post(
            "/api/references/upload?scope=global",
            headers={
                "X-CSRF-Token": csrf,
                "X-Reference-Filename": "fake.png",
            },
            content=b"<html>not a png</html>",
        )
        self.assertEqual(spoof.status_code, 400)

        # Path traversal in HTTP delete/get and manager API rejected
        trav = self.client.delete(
            "/api/references/file/global/..%2Fsecret.png",
            headers={"X-CSRF-Token": csrf},
        )
        self.assertIn(trav.status_code, (400, 404, 405))

        from web_plan_studio.security import StudioSecurityError

        with self.assertRaises(StudioSecurityError):
            self.app.state.services.references.get_reference_file("global", "../secret.png")


if __name__ == "__main__":
    unittest.main()
