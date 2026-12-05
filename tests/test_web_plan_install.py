import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import web_plan_install as installer  # noqa: E402


def snapshot(path):
    if not path.exists():
        return None
    return {
        child.relative_to(path).as_posix(): hashlib.sha256(child.read_bytes()).hexdigest()
        for child in sorted(path.rglob("*"))
        if child.is_file() and not child.is_symlink()
    }


def approve(prompt):
    return prompt.split("Ketik ", 1)[1].split(" untuk", 1)[0]


class SafeInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.home = self.root / "home"
        self.source.mkdir()
        self.target = self.home / ".claude" / "skills" / "web-plan"
        self.output = []

    def tearDown(self):
        self.temporary.cleanup()

    def write_source(self, relative, content):
        path = self.source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_install(self, apply=False, input_fn=approve):
        return installer.install_skill(
            "claude",
            self.source,
            self.home,
            apply=apply,
            input_fn=input_fn,
            output_fn=self.output.append,
        )

    def test_preview_does_not_create_target_or_change_source(self):
        self.write_source("SKILL.md", "original skill\n")
        before_source = snapshot(self.source)

        result = self.run_install()

        self.assertEqual(result.code, 0)
        self.assertFalse(self.target.exists())
        self.assertEqual(snapshot(self.source), before_source)
        self.assertTrue(result.plan.has_changes)

    def test_first_install_writes_manifest_and_verifies_files(self):
        self.write_source("SKILL.md", "skill version one\n")

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 0)
        self.assertEqual((self.target / "SKILL.md").read_text(encoding="utf-8"), "skill version one\n")
        manifest = json.loads(
            (self.target / installer.MANIFEST_NAME).read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["files"]["SKILL.md"], installer._hash_file(self.target / "SKILL.md"))
        self.assertIsNone(result.backup_path)

    def test_identical_install_is_noop(self):
        self.write_source("SKILL.md", "same\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        before = snapshot(self.target)

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 0)
        self.assertFalse(result.plan.has_changes)
        self.assertEqual(snapshot(self.target), before)
        self.assertIsNone(result.backup_path)

    def test_managed_update_creates_persistent_backup(self):
        self.write_source("SKILL.md", "version one\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        self.write_source("SKILL.md", "version two\n")

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 0)
        self.assertEqual((self.target / "SKILL.md").read_text(encoding="utf-8"), "version two\n")
        self.assertIsNotNone(result.backup_path)
        self.assertEqual(
            (result.backup_path / "SKILL.md").read_text(encoding="utf-8"),
            "version one\n",
        )
        self.assertTrue((result.backup_path / "backup-manifest.json").is_file())

    def test_user_edited_managed_file_is_conflict_and_preserved(self):
        self.write_source("SKILL.md", "managed version\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        (self.target / "SKILL.md").write_text("user customization\n", encoding="utf-8")
        self.write_source("SKILL.md", "new source version\n")
        before = snapshot(self.target)

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 2)
        self.assertIn("SKILL.md", result.plan.conflicts)
        self.assertEqual(snapshot(self.target), before)

    def test_unmanaged_files_are_preserved(self):
        self.write_source("SKILL.md", "version one\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        custom = self.target / "my-notes.md"
        custom.write_text("keep this\n", encoding="utf-8")
        self.write_source("SKILL.md", "version two\n")

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 0)
        self.assertEqual(custom.read_text(encoding="utf-8"), "keep this\n")

    def test_obsolete_managed_files_are_reported_but_not_deleted(self):
        self.write_source("SKILL.md", "skill\n")
        self.write_source("legacy.md", "old managed file\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        (self.source / "legacy.md").unlink()

        result = self.run_install(apply=True)

        self.assertEqual(result.code, 0)
        self.assertIn("legacy.md", result.plan.obsolete)
        self.assertTrue((self.target / "legacy.md").is_file())

    def test_wrong_confirmation_does_not_change_target(self):
        self.write_source("SKILL.md", "skill\n")
        result = self.run_install(apply=True, input_fn=lambda prompt: "wrong")

        self.assertEqual(result.code, 1)
        self.assertFalse(self.target.exists())

    def test_file_changed_after_preview_is_not_overwritten(self):
        self.write_source("SKILL.md", "version one\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        self.write_source("SKILL.md", "version two\n")

        def edit_after_preview(prompt):
            (self.target / "SKILL.md").write_text(
                "concurrent user edit\n", encoding="utf-8"
            )
            return approve(prompt)

        with self.assertRaises(installer.InstallError):
            self.run_install(apply=True, input_fn=edit_after_preview)

        self.assertEqual(
            (self.target / "SKILL.md").read_text(encoding="utf-8"),
            "concurrent user edit\n",
        )

    def test_new_target_appearing_after_preview_is_not_claimed(self):
        self.write_source("SKILL.md", "skill\n")

        def create_after_preview(prompt):
            self.target.mkdir(parents=True)
            (self.target / "user-file.md").write_text(
                "unmanaged\n", encoding="utf-8"
            )
            return approve(prompt)

        with self.assertRaises(installer.InstallError):
            self.run_install(apply=True, input_fn=create_after_preview)

        self.assertEqual(
            (self.target / "user-file.md").read_text(encoding="utf-8"),
            "unmanaged\n",
        )
        self.assertFalse((self.target / "SKILL.md").exists())

    def test_failure_after_file_apply_rolls_back_without_losing_backup(self):
        self.write_source("SKILL.md", "version one\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        self.write_source("SKILL.md", "version two\n")
        self.write_source("new-file.md", "added\n")
        real_replace = installer.os.replace
        failed = False

        def fail_manifest_once(source, destination):
            nonlocal failed
            if Path(destination).name == installer.MANIFEST_NAME and not failed:
                failed = True
                raise OSError("simulated failure")
            return real_replace(source, destination)

        before = snapshot(self.target)
        with patch.object(installer.os, "replace", side_effect=fail_manifest_once):
            with self.assertRaises(installer.InstallError):
                self.run_install(apply=True)

        self.assertEqual(snapshot(self.target), before)
        backup_parent = self.target.parent / ".web-plan-install-backups"
        backups = list(backup_parent.iterdir())
        self.assertEqual(len(backups), 1)
        self.assertTrue((backups[0] / installer.MANIFEST_NAME).is_file())

    def test_duplicate_manifest_keys_are_rejected_without_writes(self):
        self.write_source("SKILL.md", "skill\n")
        self.assertEqual(self.run_install(apply=True).code, 0)
        manifest_path = self.target / installer.MANIFEST_NAME
        manifest_path.write_text(
            '{"schema_version":1,"schema_version":1,"files":{}}',
            encoding="utf-8",
        )
        before = snapshot(self.target)

        with self.assertRaises(installer.InstallError):
            self.run_install(apply=True)

        self.assertEqual(snapshot(self.target), before)

    def test_cli_preview_uses_temporary_home_without_writing(self):
        cli_home = self.root / "cli-home"
        command = [
            sys.executable,
            "-B",
            str(ROOT / "scripts" / "web_plan_install.py"),
            "claude",
            "--home",
            str(cli_home),
        ]
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Preview selesai", completed.stdout)
        self.assertFalse(
            (cli_home / ".claude" / "skills" / "web-plan").exists()
        )

    def test_powershell_wrapper_defaults_to_read_only_preview(self):
        powershell = shutil.which("powershell")
        if powershell is None:
            self.skipTest("Windows PowerShell is unavailable.")
        wrapper_home = self.root / "powershell-home"
        command = [
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "scripts" / "install-skill.ps1"),
            "-Target",
            "claude",
            "-HomePath",
            str(wrapper_home),
        ]
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Preview selesai", completed.stdout)
        self.assertFalse(
            (wrapper_home / ".claude" / "skills" / "web-plan").exists()
        )


if __name__ == "__main__":
    unittest.main()
