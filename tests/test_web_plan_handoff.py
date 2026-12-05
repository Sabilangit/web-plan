import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_handoff import (  # noqa: E402
    HandoffError,
    _copy_file,
    build_handoff_plan,
    create_handoff,
    format_handoff_plan_text,
    verify_handoff_package,
)
from web_plan_integrity import (  # noqa: E402
    acknowledge_finding,
    build_manifest,
    write_approval,
)
from web_plan_validator import DOCUMENT_FILES, TIER_MATRIX  # noqa: E402


def create_ready_project(path, tier="Lite"):
    path.mkdir(parents=True, exist_ok=True)
    (path / ".web-plan.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "framework_version": "0.1.0-dev.1",
                "tier": tier,
                "privacy": {"mode": "local-only"},
            }
        ),
        encoding="utf-8",
    )
    for number, requirement in TIER_MATRIX[tier].items():
        if requirement == "Required":
            content = (
                "# Approved planning document\n\n"
                "- **Status:** `DISETUJUI`\n\n"
                "The user-approved specification is recorded here.\n"
            )
            if number == 15:
                content += (
                    "\n## Conditional Requirements\n\n"
                    "| Decision ID | Document | Trigger | State | Evidence | Reason | "
                    "Approval Status | Approved By |\n"
                    "|---|---|---|---|---|---|---|---|\n"
                )
                if tier == "Standard":
                    content += (
                        "| DEC-001 | 11-api-specification.md | "
                        "external_api_or_integration | not-triggered | "
                        "01-project-brief.md#integrations | No external API or "
                        "integration is in scope. | DISETUJUI | Pengguna |\n"
                    )
                content += (
                    "\n## Decision Lifecycle\n\n"
                    "| Event ID | Decision ID | Date | From | To | Context | Reason | "
                    "Sources | Impact | Approval Evidence |\n"
                    "|---|---|---|---|---|---|---|---|---|---|\n"
                )
            if number == 16:
                content += (
                    "\n## Change Requests\n\n"
                    "| Change ID | Created | Summary | Source Files |\n"
                    "|---|---|---|---|\n\n"
                    "## Change Request Events\n\n"
                    "| Event ID | Change ID | Date | From | To | "
                    "Reason / Evidence | Decision ID |\n"
                    "|---|---|---|---|---|---|---|\n"
                )
            (path / DOCUMENT_FILES[number]).write_text(content, encoding="utf-8")
    if TIER_MATRIX[tier][16] != "Required":
        (path / DOCUMENT_FILES[16]).write_text(
            "# Change Log\n\n- **Status:** `BELUM DIISI`\n\n"
            "## Change Requests\n\n"
            "| Change ID | Created | Summary | Source Files |\n"
            "|---|---|---|---|\n\n"
            "## Change Request Events\n\n"
            "| Event ID | Change ID | Date | From | To | Reason / Evidence | Decision ID |\n"
            "|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    (path / "progress").mkdir()
    progress_rows = []
    for number, filename in DOCUMENT_FILES.items():
        requirement = TIER_MATRIX[tier][number]
        status = (
            "DISETUJUI"
            if requirement == "Required"
            else "DILEWATI (TIDAK RELEVAN)"
            if requirement == "N/A"
            else "BELUM DIISI"
        )
        progress_rows.append(
            f"| {number:02d} | `{filename}` | - | `{status}` | - |"
        )
    (path / "progress" / "PROGRESS.md").write_text(
        "# Progress\n\n" + "\n".join(progress_rows) + "\n", encoding="utf-8"
    )
    (path / "assets").mkdir()
    (path / "assets" / "brand-mark.svg").write_text(
        "<svg xmlns=\"http://www.w3.org/2000/svg\" />\n", encoding="utf-8"
    )
    subprocess.run(
        ["git", "-C", str(path), "init", "-q"],
        check=True,
        capture_output=True,
    )
    manifest = build_manifest(path)
    write_approval(path, manifest.fingerprint)
    acknowledge_finding(path, manifest.fingerprint, "PRIV-REMOTE-UNKNOWN")
    return path


def snapshot_files(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


class HandoffTests(unittest.TestCase):
    def test_malformed_metadata_still_produces_a_blocked_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "legacy"
            source.mkdir()
            (source / ".web-plan.json").write_text(
                '{"schema_version":2,"schema_version":2}', encoding="utf-8"
            )

            plan = build_handoff_plan(source, root / "output")

            self.assertEqual(plan.readiness.state, "BLOCKED")
            self.assertEqual(plan.included, ())
            self.assertFalse((root / "output").exists())

    def test_secret_finding_blocks_handoff_without_exposing_value(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            secret = "UnitTestSecretValue0123456789"
            brief = source / "01-project-brief.md"
            brief.write_text(
                brief.read_text(encoding="utf-8")
                + f'\napi_key = "{secret}"\n',
                encoding="utf-8",
            )

            plan = build_handoff_plan(source, root / "output")
            output = format_handoff_plan_text(plan) + json.dumps(plan.to_dict())

            self.assertEqual(plan.readiness.state, "BLOCKED")
            self.assertNotIn(secret, output)
            self.assertFalse((root / "output").exists())

    def test_create_and_verify_package_without_changing_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            destination = root / "handoff"
            before = snapshot_files(source)
            plan = build_handoff_plan(source, destination)

            self.assertEqual(plan.readiness.state, "READY")
            self.assertIn("17-coding-handoff.md", plan.included)
            self.assertIn("assets/brand-mark.svg", plan.included)
            self.assertNotIn(".web-plan.json", plan.included)
            self.assertFalse(destination.exists())
            self.assertEqual(snapshot_files(source), before)

            result = create_handoff(plan, confirmed=True)
            verification = verify_handoff_package(destination, source)

            self.assertTrue(result.verified)
            self.assertTrue(verification.verified)
            self.assertTrue(verification.source_verified)
            self.assertEqual(result.source_fingerprint, verification.source_fingerprint)
            self.assertTrue((destination / "handoff-manifest.json").is_file())
            self.assertFalse((destination / ".web-plan.json").exists())
            self.assertTrue((destination / "assets" / "brand-mark.svg").is_file())
            self.assertEqual(snapshot_files(source), before)

    def test_ready_handoff_succeeds_for_each_project_tier(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for tier in ("Lite", "Standard", "Full"):
                with self.subTest(tier=tier):
                    source = create_ready_project(root / tier, tier)
                    destination = root / (tier + "-handoff")
                    plan = build_handoff_plan(source, destination)
                    self.assertEqual(plan.readiness.state, "READY")

                    result = create_handoff(plan, confirmed=True)
                    self.assertTrue(result.verified)
                    self.assertTrue(
                        verify_handoff_package(destination, source).source_verified
                    )

    def test_refuses_non_ready_project_and_existing_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            target = root / "existing"
            target.mkdir()
            sentinel = target / "keep.txt"
            sentinel.write_text("user data", encoding="utf-8")

            with self.assertRaisesRegex(HandoffError, "already exists"):
                build_handoff_plan(source, target)

            (source / "01-project-brief.md").unlink()
            plan = build_handoff_plan(source, root / "blocked-output")
            self.assertNotEqual(plan.readiness.state, "READY")
            with self.assertRaisesRegex(HandoffError, "READY"):
                create_handoff(plan, confirmed=True)

            self.assertEqual(sentinel.read_text(encoding="utf-8"), "user data")
            self.assertFalse((root / "blocked-output").exists())

    def test_refuses_destination_inside_source_and_cleans_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            with self.assertRaisesRegex(HandoffError, "outside the source"):
                build_handoff_plan(source, source / "handoff")

            destination = root / "partial"
            original_copy = _copy_file
            copied = 0

            def fail_during_publish(source_file, target_file):
                nonlocal copied
                if destination in target_file.parents:
                    copied += 1
                    if copied == 2:
                        raise HandoffError("simulated copy failure")
                return original_copy(source_file, target_file)

            plan = build_handoff_plan(source, destination)
            with patch(
                "web_plan_handoff._copy_file", side_effect=fail_during_publish
            ):
                with self.assertRaisesRegex(HandoffError, "partial package output was cleaned"):
                    create_handoff(plan, confirmed=True)

            self.assertFalse(destination.exists())

    def test_verifier_detects_tampered_package_and_changed_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            destination = root / "handoff"
            create_handoff(
                build_handoff_plan(source, destination), confirmed=True
            )

            handoff_doc = destination / "17-coding-handoff.md"
            original = handoff_doc.read_text(encoding="utf-8")
            handoff_doc.write_text(original + "\nTampered.\n", encoding="utf-8")
            with self.assertRaisesRegex(HandoffError, "inventory or SHA-256"):
                verify_handoff_package(destination)

            handoff_doc.write_text(original, encoding="utf-8")
            (source / "01-project-brief.md").write_text(
                "Changed after handoff.\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(HandoffError, "no longer matches"):
                verify_handoff_package(destination, source)

    def test_cli_creates_and_verifies_a_confirmed_folder_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = create_ready_project(root / "source")
            destination = root / "handoff"
            cli = ROOT / "scripts" / "web-plan.py"

            created = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(cli),
                    "handoff",
                    str(source),
                    str(destination),
                    "--yes",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertIn("Handoff verified:", created.stdout)

            verified = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(cli),
                    "verify-handoff",
                    str(destination),
                    "--source",
                    str(source),
                    "--format",
                    "json",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(verified.returncode, 0, verified.stderr)
            result = json.loads(verified.stdout)
            self.assertTrue(result["verified"])
            self.assertTrue(result["source_verified"])


if __name__ == "__main__":
    unittest.main()
