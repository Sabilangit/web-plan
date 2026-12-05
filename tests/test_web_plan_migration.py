import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import web_plan_migration as migration  # noqa: E402
from web_plan_integrity import get_approval_state  # noqa: E402


def create_v1_project(path, approval=True):
    path.mkdir(parents=True, exist_ok=True)
    metadata = {
        "schema_version": 1,
        "framework_version": "0.1.0-dev.1",
        "tier": "Lite",
        "privacy": {"mode": "local-only"},
        "extensions": {"custom": "do-not-print-this-value"},
    }
    if approval:
        metadata["approval"] = {"fingerprint": "sha256:" + ("a" * 64)}
    metadata_path = path / ".web-plan.json"
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (path / "01-project-brief.md").write_text("Project notes\n", encoding="utf-8")
    return metadata_path


def snapshot(path):
    return {
        item.relative_to(path).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in sorted(path.rglob("*"))
        if item.is_file() and not item.is_symlink()
    }


def approve(prompt):
    return prompt.split("Ketik ", 1)[1].split(" untuk", 1)[0]


class SafeMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.project = self.root / "sample"
        self.project.mkdir()
        self.output = []

    def tearDown(self):
        self.temporary.cleanup()

    def run_migration(self, apply=False, input_fn=approve):
        return migration.migrate_project(
            self.project,
            apply=apply,
            input_fn=input_fn,
            output_fn=self.output.append,
        )

    def test_preview_is_read_only_and_does_not_print_metadata_values(self):
        metadata = create_v1_project(self.project)
        before = snapshot(self.project)

        result = self.run_migration()

        self.assertEqual(result.code, 0)
        self.assertEqual(snapshot(self.project), before)
        self.assertIn("Metadata schema: v1 -> v2", "\n".join(self.output))
        self.assertNotIn("do-not-print-this-value", "\n".join(self.output))
        self.assertIn("legacy_approval_v1", "\n".join(self.output))
        self.assertEqual(json.loads(metadata.read_text())["schema_version"], 1)

    def test_apply_archives_legacy_approval_and_creates_exact_backup(self):
        metadata_path = create_v1_project(self.project, approval=True)
        original_bytes = metadata_path.read_bytes()

        result = self.run_migration(apply=True)

        self.assertEqual(result.code, 0)
        migrated = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(migrated["schema_version"], 2)
        self.assertNotIn("approval", migrated)
        self.assertEqual(
            migrated["extensions"]["web_plan"]["legacy_approval_v1"],
            {"fingerprint": "sha256:" + ("a" * 64)},
        )
        self.assertEqual(get_approval_state(self.project).state, "MISSING")
        self.assertEqual(result.backup_path.read_bytes(), original_bytes)

    def test_apply_without_legacy_approval_keeps_existing_extensions(self):
        metadata_path = create_v1_project(self.project, approval=False)

        result = self.run_migration(apply=True)

        self.assertEqual(result.code, 0)
        migrated = json.loads(metadata_path.read_text(encoding="utf-8"))
        self.assertEqual(migrated["schema_version"], 2)
        self.assertEqual(migrated["extensions"], {"custom": "do-not-print-this-value"})
        self.assertFalse(result.plan.preserved_legacy_approval)

    def test_wrong_confirmation_does_not_write_or_create_backup(self):
        metadata_path = create_v1_project(self.project)
        before = snapshot(self.project)

        result = self.run_migration(apply=True, input_fn=lambda prompt: "wrong")

        self.assertEqual(result.code, 1)
        self.assertEqual(snapshot(self.project), before)
        self.assertFalse((self.project / ".web-plan").exists())

    def test_metadata_change_after_preview_cancels_migration(self):
        metadata_path = create_v1_project(self.project)

        def edit_after_preview(prompt):
            metadata_path.write_text(
                metadata_path.read_text(encoding="utf-8") + " ",
                encoding="utf-8",
            )
            return approve(prompt)

        with self.assertRaises(migration.MigrationError):
            self.run_migration(apply=True, input_fn=edit_after_preview)

        self.assertEqual(
            json.loads(metadata_path.read_text(encoding="utf-8"))["schema_version"],
            1,
        )
        self.assertFalse((self.project / ".web-plan" / "backups").exists())

    def test_verification_failure_restores_original_metadata(self):
        metadata_path = create_v1_project(self.project)
        original_bytes = metadata_path.read_bytes()

        with patch.object(
            migration,
            "get_approval_state",
            return_value=SimpleNamespace(state="STALE"),
        ):
            with self.assertRaisesRegex(migration.MigrationError, "dipulihkan"):
                self.run_migration(apply=True)

        self.assertEqual(metadata_path.read_bytes(), original_bytes)
        self.assertEqual(json.loads(metadata_path.read_text())["schema_version"], 1)

    def test_unsupported_schema_and_duplicate_keys_are_rejected(self):
        metadata_path = create_v1_project(self.project, approval=False)
        metadata_path.write_text(
            '{"schema_version":3,"framework_version":"0.1.0",'
            '"tier":"Lite","privacy":{"mode":"local-only"}}',
            encoding="utf-8",
        )
        with self.assertRaises(migration.MigrationError):
            migration.build_migration_plan(self.project)
        metadata_path.write_text(
            '{"schema_version":1,"schema_version":1,'
            '"framework_version":"0.1.0","tier":"Lite",'
            '"privacy":{"mode":"local-only"}}',
            encoding="utf-8",
        )
        with self.assertRaises(migration.MigrationError):
            migration.build_migration_plan(self.project)

    def test_cli_migration_preview_does_not_write_project(self):
        create_v1_project(self.project)
        before = snapshot(self.project)
        completed = subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "scripts" / "web-plan.py"),
                "migrate",
                str(self.project),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Preview migrasi selesai", completed.stdout)
        self.assertEqual(snapshot(self.project), before)


if __name__ == "__main__":
    unittest.main()
