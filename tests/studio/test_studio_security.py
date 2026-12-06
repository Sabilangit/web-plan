"""Security tests for Web Plan Studio (Section 10 requirements)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from web_plan_studio.security import (
    StudioSecurityError,
    detect_high_confidence_secrets,
    redact_secrets,
    safe_resolve_within,
    validate_bind_host,
    validate_subprocess_argv,
)
from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def _auth_browser(self) -> str:
        res = self.client.post("/api/auth/bootstrap", json={"token": self.token})
        self.assertEqual(res.status_code, 200)
        return res.json()["csrf_token"]

    def _create_project(self, csrf: str, slug: str = "sec-proj") -> tuple[str, str]:
        res = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": csrf},
            json={
                "slug": slug,
                "display_name": "Security Test App",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Aplikasi uji keamanan",
                "confirmed": True,
                "confirmation_phrase": f"CREATE {slug}",
            },
        )
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["project"]["slug"], res.json()["session"]["id"]

    def test_unauthorized_access_and_invalid_session(self) -> None:
        r1 = self.client.get("/api/projects")
        self.assertEqual(r1.status_code, 401)

        r2 = self.client.get("/api/projects", headers={"Authorization": "Bearer wrong-token"})
        self.assertEqual(r2.status_code, 401)

        r3 = self.client.post("/api/auth/bootstrap", json={"token": "bad-token-value"})
        self.assertEqual(r3.status_code, 401)

    def test_csrf_and_origin_and_host_validation(self) -> None:
        csrf = self._auth_browser()

        # Missing CSRF on mutating request -> 403
        r_no_csrf = self.client.post("/api/projects/recommend-tier", json={"idea_text": "test"})
        self.assertEqual(r_no_csrf.status_code, 403)

        # Wrong CSRF -> 403
        r_bad_csrf = self.client.post(
            "/api/projects/recommend-tier",
            headers={"X-CSRF-Token": "wrong"},
            json={"idea_text": "test"},
        )
        self.assertEqual(r_bad_csrf.status_code, 403)

        # Cross-origin Origin header -> 403
        r_evil_origin = self.client.post(
            "/api/projects/recommend-tier",
            headers={"X-CSRF-Token": csrf, "Origin": "https://evil.example"},
            json={"idea_text": "test"},
        )
        self.assertEqual(r_evil_origin.status_code, 403)

        # DNS rebinding Host header -> 403
        r_bad_host = self.client.get("/api/health", headers={"Host": "evil.attacker.com:8765"})
        self.assertEqual(r_bad_host.status_code, 403)

        # Non-loopback bind refused without explicit dual flags
        with self.assertRaises(StudioSecurityError):
            validate_bind_host("0.0.0.0", allow_lan=False, i_understand_lan_risk=False)
        with self.assertRaises(StudioSecurityError):
            validate_bind_host("0.0.0.0", allow_lan=True, i_understand_lan_risk=False)

    def test_path_traversal_and_symlink_escape_rejected(self) -> None:
        csrf = self._auth_browser()
        slug, _ = self._create_project(csrf)
        proj_dir = self.cfg.workspace_root / slug

        for bad in ("../outside.md", "sub/../../outside.md", "/etc/passwd", "C:\\Windows\\win.ini", "CON.md"):
            with self.assertRaises(StudioSecurityError):
                safe_resolve_within(proj_dir, bad)

        r_api_trav = self.client.get(
            f"/api/projects/{slug}/documents/..%2F..%2FREADME.md",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertIn(r_api_trav.status_code, (403, 404))

        outside = self.tmp / "secret-outside.md"
        outside.write_text("top secret", encoding="utf-8")
        link_path = proj_dir / "linked.md"
        try:
            link_path.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation unavailable without elevated privilege.")
        with self.assertRaises(StudioSecurityError):
            safe_resolve_within(proj_dir, "linked.md")

    def test_unsafe_subprocess_arguments_rejected(self) -> None:
        dummy_exe = Path(self.tmp / "claude.exe")
        dummy_exe.write_text("stub", encoding="utf-8")

        with self.assertRaises(StudioSecurityError):
            validate_subprocess_argv("powershell.exe", ["-Command", "whoami"], allowed_executables=["claude.exe"])
        with self.assertRaises(StudioSecurityError):
            validate_subprocess_argv(str(dummy_exe), ["--flag", "line1\nrm -rf"], allowed_executables=["claude.exe"])
        argv = validate_subprocess_argv(str(dummy_exe), ["--version"], allowed_executables=["claude.exe"])
        self.assertEqual(argv, [str(dummy_exe), "--version"])

    def test_file_overwrite_conflict_detection(self) -> None:
        csrf = self._auth_browser()
        slug, _ = self._create_project(csrf)
        doc = self.client.get(f"/api/projects/{slug}/documents/01-project-brief.md").json()

        # Simulate external edit on disk outside Studio
        disk_file = self.cfg.workspace_root / slug / "01-project-brief.md"
        disk_file.write_text(doc["content"] + "\n<!-- external user edit -->\n", encoding="utf-8")

        r_conflict = self.client.put(
            f"/api/projects/{slug}/documents/01-project-brief.md",
            headers={"X-CSRF-Token": csrf},
            json={
                "content": "# Attempted Overwrite",
                "status": "MENUNGGU PERSETUJUAN",
                "base_sha256": doc["sha256"],
            },
        )
        self.assertEqual(r_conflict.status_code, 409)
        self.assertIn("external user edit", disk_file.read_text(encoding="utf-8"))

    def test_secret_detection_and_redaction(self) -> None:
        csrf = self._auth_browser()
        slug, _ = self._create_project(csrf)
        doc = self.client.get(f"/api/projects/{slug}/documents/01-project-brief.md").json()
        fake_gh = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        self.assertIn("github-token", detect_high_confidence_secrets(fake_gh))
        redacted = redact_secrets(f"token={fake_gh} studio={self.token}", (self.token,))
        self.assertNotIn(fake_gh, redacted)
        self.assertNotIn(self.token, redacted)

        r_write = self.client.put(
            f"/api/projects/{slug}/documents/01-project-brief.md",
            headers={"X-CSRF-Token": csrf},
            json={
                "content": f"# Brief\nAPI Token: {fake_gh}\n",
                "status": "MENUNGGU PERSETUJUAN",
                "base_sha256": doc["sha256"],
            },
        )
        self.assertEqual(r_write.status_code, 400)

    def test_session_isolation_for_bridge_tokens(self) -> None:
        csrf = self._auth_browser()
        _, sess1 = self._create_project(csrf, "iso-one")
        _, sess2 = self._create_project(csrf, "iso-two")

        services = self.app.state.services
        tok1 = services.sessions.rotate_agent_token(sess1)

        # Agent token from sess1 must work on sess1
        r_ok = self.client.post(
            "/api/bridge/heartbeat",
            headers={"Authorization": f"Bearer {tok1}", "X-WebPlan-Session": sess1},
        )
        self.assertEqual(r_ok.status_code, 200)

        # Agent token from sess1 MUST be rejected on sess2
        r_cross = self.client.post(
            "/api/bridge/heartbeat",
            headers={"Authorization": f"Bearer {tok1}", "X-WebPlan-Session": sess2},
        )
        self.assertEqual(r_cross.status_code, 403)
        # No agent token leak in error payload
        self.assertNotIn(tok1, r_cross.text)

    def test_oversized_request_payload_is_rejected_with_413(self) -> None:
        csrf = self._auth_browser()
        r_big = self.client.post(
            "/api/projects/recommend-tier",
            headers={
                "X-CSRF-Token": csrf,
                "Content-Length": str(self.cfg.max_request_bytes + 1024),
            },
            json={"idea_text": "small body with huge claimed content-length"},
        )
        self.assertEqual(r_big.status_code, 413)


if __name__ == "__main__":
    unittest.main()
