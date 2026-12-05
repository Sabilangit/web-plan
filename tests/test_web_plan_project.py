import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_project import (  # noqa: E402
    ProjectInitError,
    build_initialization_plan,
    confirm_and_initialize,
    initialize_project,
)
from web_plan_validator import DOCUMENT_FILES, TIER_MATRIX, validate_project  # noqa: E402


def create_framework(path):
    path.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "02-project-template", path / "02-project-template")
    shutil.copyfile(ROOT / "VERSION", path / "VERSION")
    return path


class ProjectInitializationTests(unittest.TestCase):
    def test_all_tiers_initialize_metadata_and_progress_from_matrix(self):
        for tier in ("Lite", "Standard", "Full"):
            with self.subTest(tier=tier), tempfile.TemporaryDirectory() as directory:
                framework = create_framework(Path(directory) / "framework")
                plan = initialize_project(
                    framework, "sample-project", tier, confirmed=True
                )
                project = framework / "projects" / "sample-project"
                metadata = json.loads((project / ".web-plan.json").read_text(encoding="utf-8"))
                progress = (project / "progress" / "PROGRESS.md").read_text(encoding="utf-8")
                report = validate_project(project, framework_root=framework, stage="draft")

                self.assertEqual(plan.tier, tier)
                self.assertEqual(metadata["schema_version"], 2)
                self.assertEqual(metadata["framework_version"], (framework / "VERSION").read_text(encoding="utf-8").strip())
                self.assertEqual(metadata["privacy"], {"mode": "local-only"})
                self.assertNotIn("approval", metadata)
                self.assertEqual(report.tier, tier)
                self.assertFalse(any(f.rule_id.startswith("META-") and f.severity == "ERROR" for f in report.findings))
                for number, requirement in TIER_MATRIX[tier].items():
                    filename = DOCUMENT_FILES[number]
                    if requirement == "N/A":
                        self.assertIn(f"| {number:02d} | `{filename}` | Tidak | `DILEWATI (TIDAK RELEVAN)` |", progress)
                    elif requirement == "Conditional":
                        self.assertIn(f"| {number:02d} | `{filename}` | Kondisional | `BELUM DIISI` |", progress)
                    elif requirement == "Optional":
                        self.assertIn(f"| {number:02d} | `{filename}` | Opsional | `BELUM DIISI` |", progress)
                    else:
                        self.assertIn(f"| {number:02d} | `{filename}` | Ya | `BELUM DIISI` |", progress)

    def test_existing_destination_is_not_modified(self):
        with tempfile.TemporaryDirectory() as directory:
            framework = create_framework(Path(directory) / "framework")
            target = framework / "projects" / "existing"
            target.mkdir(parents=True)
            sentinel = target / "keep.txt"
            sentinel.write_text("user data", encoding="utf-8")

            with self.assertRaisesRegex(ProjectInitError, "sudah ada"):
                initialize_project(framework, "existing", "Lite", confirmed=True)

            self.assertEqual(sentinel.read_text(encoding="utf-8"), "user data")

    def test_invalid_name_and_missing_confirmation_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            framework = create_framework(Path(directory) / "framework")

            with self.assertRaises(ProjectInitError):
                build_initialization_plan(framework, "../unsafe", "Lite")
            with self.assertRaisesRegex(ProjectInitError, "explicit confirmation"):
                initialize_project(framework, "safe", "Lite")
            with self.assertRaisesRegex(ProjectInitError, "Konfirmasi tidak cocok"):
                confirm_and_initialize(
                    framework,
                    "safe",
                    "Lite",
                    input_fn=lambda _: "no",
                    output_fn=lambda _: None,
                )

            self.assertFalse((framework / "projects" / "safe").exists())

    def test_partial_output_is_cleaned_after_copy_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            framework = create_framework(Path(directory) / "framework")
            target = framework / "projects" / "failure-case"
            original_copy = __import__("web_plan_project")._copy_file_exclusive

            def fail_for_target(source, destination):
                if target in destination.parents:
                    raise ProjectInitError("simulated write failure")
                return original_copy(source, destination)

            with patch("web_plan_project._copy_file_exclusive", side_effect=fail_for_target):
                with self.assertRaisesRegex(ProjectInitError, "output parsial dibersihkan"):
                    initialize_project(framework, "failure-case", "Full", confirmed=True)

            self.assertFalse(target.exists())

    def test_project_creation_does_not_change_gitignore_or_templates(self):
        with tempfile.TemporaryDirectory() as directory:
            framework = create_framework(Path(directory) / "framework")
            gitignore = framework / ".gitignore"
            gitignore.write_text("keep-existing-ignore-rules\n", encoding="utf-8")
            before_template = {
                path.relative_to(framework / "02-project-template").as_posix():
                path.read_bytes()
                for path in (framework / "02-project-template").rglob("*")
                if path.is_file()
            }

            initialize_project(framework, "no-git-mutation", "Standard", confirmed=True)

            after_template = {
                path.relative_to(framework / "02-project-template").as_posix():
                path.read_bytes()
                for path in (framework / "02-project-template").rglob("*")
                if path.is_file()
            }
            self.assertEqual(gitignore.read_text(encoding="utf-8"), "keep-existing-ignore-rules\n")
            self.assertEqual(before_template, after_template)


if __name__ == "__main__":
    unittest.main()
