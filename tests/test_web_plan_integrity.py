import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import web_plan_integrity as integrity  # noqa: E402
from web_plan_integrity import (  # noqa: E402
    IntegrityError,
    build_manifest,
    compare_manifests,
    get_approval_state,
    safe_display_path,
    write_approval,
)

CLI_SPEC = importlib.util.spec_from_file_location(
    "web_plan_integrity_cli", ROOT / "scripts" / "web-plan.py"
)
WEB_PLAN_CLI = importlib.util.module_from_spec(CLI_SPEC)
CLI_SPEC.loader.exec_module(WEB_PLAN_CLI)


def create_v2_project(path):
    path.mkdir(parents=True, exist_ok=True)
    (path / ".web-plan.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "framework_version": "0.1.0-dev.1",
                "tier": "Lite",
                "privacy": {"mode": "local-only"},
                "extensions": {},
            }
        ),
        encoding="utf-8",
    )
    return path


def snapshot(path):
    return {
        child.relative_to(path).as_posix(): hashlib.sha256(child.read_bytes()).hexdigest()
        for child in sorted(path.rglob("*"))
        if child.is_file() and not child.is_symlink()
    }


class FingerprintTests(unittest.TestCase):
    def test_project_fingerprint_matches_canonical_golden_value(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            (project / "notes.md").write_bytes(b"golden\r\n")
            manifest = build_manifest(project)
        self.assertEqual(
            manifest.fingerprint,
            "sha256:ed80ac5cedf8d0c88b929b57ba0dd8e07745fedd0b0b05d07e45bc50a4cdc554",
        )

    def test_text_fingerprint_normalizes_bom_and_line_endings(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            document = project / "notes.md"
            document.write_bytes(b"\xef\xbb\xbfline one\r\nline two\rline three")
            first = build_manifest(project)
            document.write_bytes(b"line one\nline two\nline three")
            second = build_manifest(project)
        self.assertEqual(first.fingerprint, second.fingerprint)

    def test_binary_is_hashed_as_raw_bytes_and_custom_files_are_included(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            asset = project / "custom.bin"
            asset.write_bytes(b"\x00binary\r\n")
            first = build_manifest(project)
            first_entry = next(item for item in first.files if item.path == "custom.bin")
            self.assertEqual(first_entry.sha256, hashlib.sha256(b"\x00binary\r\n").hexdigest())
            asset.write_bytes(b"\x00binary\n")
            second = build_manifest(project)
        self.assertNotEqual(first.fingerprint, second.fingerprint)

    def test_approval_is_excluded_but_other_metadata_is_included(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            before = build_manifest(project)
            metadata_path = project / ".web-plan.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["approval"] = {
                "fingerprint": "sha256:" + "0" * 64,
                "unvalidated-example": True,
            }
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            approval_only = build_manifest(project)
            metadata["tier"] = "Standard"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            changed_metadata = build_manifest(project)
        self.assertEqual(before.fingerprint, approval_only.fingerprint)
        self.assertNotEqual(approval_only.fingerprint, changed_metadata.fingerprint)

    def test_exclusion_policy_is_path_based_and_versioned(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            for relative in (
                ".git/config",
                ".web-plan/cache/cache.json",
                ".web-plan/reports/report.txt",
                ".web-plan/tmp/transient.tmp",
                ".web-plan/backups/old.json",
                "__pycache__/module.pyc",
                "node_modules/pkg/index.js",
            ):
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("generated", encoding="utf-8")
            manifest = build_manifest(project)
            paths = {entry.path for entry in manifest.files}
        self.assertEqual(integrity.EXCLUSION_POLICY_VERSION, 1)
        self.assertEqual(paths, {".web-plan.json"})

    def test_add_delete_and_rename_are_reported_as_file_changes(self):
        old = [
            {"path": "keep.md", "sha256": "a" * 64},
            {"path": "old.md", "sha256": "b" * 64},
            {"path": "change.md", "sha256": "c" * 64},
        ]
        current = [
            integrity.ManifestEntry("keep.md", "a" * 64),
            integrity.ManifestEntry("new.md", "b" * 64),
            integrity.ManifestEntry("change.md", "d" * 64),
        ]
        changes = compare_manifests(old, current)
        self.assertEqual(changes.added, ("new.md",))
        self.assertEqual(changes.deleted, ("old.md",))
        self.assertEqual(changes.modified, ("change.md",))

    def test_real_file_rename_is_reported_as_delete_and_add(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            old_path = project / "old-name.md"
            old_path.write_text("same contents", encoding="utf-8")
            previous = build_manifest(project)
            old_path.rename(project / "new-name.md")
            current = build_manifest(project)
            changes = compare_manifests(
                [entry.to_dict() for entry in previous.files], current.files
            )
        self.assertEqual(changes.added, ("new-name.md",))
        self.assertEqual(changes.deleted, ("old-name.md",))

    def test_casefold_collision_is_rejected_when_filesystem_supports_it(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            (project / "A.md").write_text("one", encoding="utf-8")
            (project / "a.md").write_text("two", encoding="utf-8")
            if (project / "A.md").read_text(encoding="utf-8") != "one":
                self.skipTest("Filesystem is case-insensitive.")
            with self.assertRaises(IntegrityError):
                build_manifest(project)

    def test_unicode_normalization_collision_is_rejected_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            composed = project / "\u00e9.md"
            decomposed = project / "e\u0301.md"
            composed.write_text("one", encoding="utf-8")
            decomposed.write_text("two", encoding="utf-8")
            if composed.read_text(encoding="utf-8") != "one":
                self.skipTest("Filesystem normalizes or aliases Unicode names.")
            with self.assertRaises(IntegrityError):
                build_manifest(project)

    def test_symlink_is_rejected_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            outside = Path(directory) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            link = project / "linked.txt"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Creating symlinks is unavailable.")
            with self.assertRaises(IntegrityError):
                build_manifest(project)

    @unittest.skipUnless(os.name == "nt", "Windows junctions are platform-specific.")
    def test_windows_junction_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            outside = Path(directory) / "outside"
            outside.mkdir()
            junction = project / "linked-directory"
            result = subprocess.run(
                ["cmd.exe", "/c", "mklink", "/J", str(junction), str(outside)],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            if result.returncode != 0:
                self.skipTest("Creating a Windows junction is unavailable.")
            with self.assertRaises(IntegrityError):
                build_manifest(project)

    def test_unreadable_file_is_not_silently_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            target = project / "notes.txt"
            target.write_text("content", encoding="utf-8")
            original_open = Path.open

            def failing_open(path, *args, **kwargs):
                if path == target:
                    raise PermissionError("hidden system detail")
                return original_open(path, *args, **kwargs)

            with patch.object(Path, "open", failing_open):
                with self.assertRaisesRegex(IntegrityError, "tidak dapat dibaca"):
                    build_manifest(project)

    def test_file_change_during_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            target = project / "notes.md"
            target.write_text("first", encoding="utf-8")
            original_detector = integrity._is_utf8_text

            def mutate_after_detection(path, signature):
                is_text = original_detector(path, signature)
                if path == target:
                    path.write_text("second", encoding="utf-8")
                return is_text

            with patch.object(integrity, "_is_utf8_text", mutate_after_detection):
                with self.assertRaisesRegex(IntegrityError, "berubah"):
                    build_manifest(project)

    def test_duplicate_metadata_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            (project / ".web-plan.json").write_text(
                '{"schema_version":2,"schema_version":2}', encoding="utf-8"
            )
            with self.assertRaisesRegex(IntegrityError, "duplikat"):
                build_manifest(project)


class ApprovalTests(unittest.TestCase):
    def test_v2_approval_lifecycle_missing_current_then_stale(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            self.assertEqual(get_approval_state(project).state, "MISSING")
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint, "Project owner")
            self.assertEqual(get_approval_state(project).state, "CURRENT")
            (project / "custom.md").write_text("changed", encoding="utf-8")
            state = get_approval_state(project)
        self.assertEqual(state.state, "STALE")
        self.assertEqual(state.changes.added, ("custom.md",))

    def test_traceability_graph_is_scoped_and_invalidates_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            graph_path = project / ".web-plan" / "traceability.json"
            graph_path.parent.mkdir(parents=True)
            graph_path.write_text(
                '{"schema_version":1,"edges":[]}', encoding="utf-8"
            )
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint)
            graph_path.write_text(
                '{"schema_version":1,"edges":[{"from":"REQ-01","to":"FEAT-01",'
                '"relation":"implemented_by","reason":"Reason."}]}',
                encoding="utf-8",
            )

            state = get_approval_state(project)

        self.assertEqual(state.state, "STALE")
        self.assertEqual(state.changes.modified, (".web-plan/traceability.json",))

    def test_v1_approval_is_legacy_unverifiable_and_bad_v2_is_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            metadata_path = project / ".web-plan.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["schema_version"] = 1
            metadata["approval"] = {"fingerprint": "sha256:" + "a" * 64}
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            self.assertEqual(get_approval_state(project).state, "LEGACY_UNVERIFIABLE")
            metadata["schema_version"] = 2
            metadata["approval"] = {"fingerprint": "bad"}
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            self.assertEqual(get_approval_state(project).state, "INVALID")

    def test_approval_write_is_atomic_and_does_not_leave_temp_files(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint)
            approval = json.loads((project / ".web-plan.json").read_text(encoding="utf-8"))[
                "approval"
            ]
            temp_files = list((project / ".web-plan" / "tmp").iterdir())
            state = get_approval_state(project)
        self.assertEqual(approval["fingerprint"], manifest.fingerprint)
        self.assertEqual(temp_files, [])
        self.assertEqual(integrity.MANIFEST_VERSION, 1)
        self.assertEqual(state.state, "CURRENT")

    def test_approval_label_rejects_secret_without_echo(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz0123456789"
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            with self.assertRaises(IntegrityError) as raised:
                write_approval(project, manifest.fingerprint, secret)
        self.assertNotIn(secret, str(raised.exception))

    def test_approval_aborts_if_files_change_after_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            (project / "notes.md").write_text("changed after preview", encoding="utf-8")
            before = snapshot(project)
            with self.assertRaisesRegex(IntegrityError, "Fingerprint berubah"):
                write_approval(project, manifest.fingerprint)
            self.assertEqual(before, snapshot(project))
            self.assertFalse((project / ".web-plan" / "tmp").exists())

    def test_status_command_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            before = snapshot(project)
            stdout = io.StringIO()
            with patch.object(sys, "argv", ["web-plan.py", "status", str(project)]):
                with contextlib.redirect_stdout(stdout):
                    code = WEB_PLAN_CLI.main()
            after = snapshot(project)
        self.assertEqual(code, 1)
        self.assertIn("MISSING", stdout.getvalue())
        self.assertEqual(before, after)

    def test_changes_command_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint)
            (project / "changed.md").write_text("new", encoding="utf-8")
            before = snapshot(project)
            stdout = io.StringIO()
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "changes", str(project), "--format", "json"],
            ):
                with contextlib.redirect_stdout(stdout):
                    code = WEB_PLAN_CLI.main()
            after = snapshot(project)
        self.assertEqual(code, 1)
        self.assertIn("changed.md", stdout.getvalue())
        self.assertEqual(before, after)

    def test_cli_approval_requires_exact_fingerprint_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            before = snapshot(project)
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "approve", str(project)],
            ):
                with patch("builtins.input", side_effect=["not-the-fingerprint"]):
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(
                        io.StringIO()
                    ):
                        code = WEB_PLAN_CLI.main()
            self.assertEqual(code, 1)
            self.assertEqual(before, snapshot(project))
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "approve", str(project)],
            ):
                with patch("builtins.input", side_effect=[manifest.fingerprint, "Owner"]):
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = WEB_PLAN_CLI.main()
            state = get_approval_state(project)
        self.assertEqual(code, 0)
        self.assertEqual(state.state, "CURRENT")

    def test_cli_acknowledgment_requires_fingerprint_and_exact_phrase(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            metadata_path = project / ".web-plan.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["privacy"]["mode"] = "local-only"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            (project / "brief.md").write_text("planning", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(project), "init", "-q"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(project), "add", "brief.md"],
                check=True,
                capture_output=True,
            )
            current = build_manifest(project)
            write_approval(project, current.fingerprint)

            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "acknowledge", str(project), "PRIV-LOCAL-TRACKED"],
            ):
                with patch(
                    "builtins.input",
                    side_effect=[
                        current.fingerprint,
                        "ACK PRIV-LOCAL-TRACKED",
                        "Project owner",
                    ],
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = WEB_PLAN_CLI.main()

            approval = json.loads(metadata_path.read_text(encoding="utf-8"))["approval"]
            state = get_approval_state(project)

        self.assertEqual(code, 0)
        self.assertEqual(state.state, "CURRENT")
        self.assertEqual(
            approval["acknowledged_findings"][0]["finding_id"],
            "PRIV-LOCAL-TRACKED",
        )

    def test_cli_approves_conditional_only_after_explicit_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            metadata_path = project / ".web-plan.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["tier"] = "Standard"
            metadata["privacy"]["mode"] = "private-git"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            (project / "15-decision-log.md").write_text(
                "# Decision log\n\n"
                "## Conditional Requirements\n\n"
                "| Decision ID | Document | Trigger | State | Evidence | Reason | "
                "Approval Status | Approved By |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| DEC-012 | 11-api-specification.md | external_api_or_integration | "
                "triggered | 01-project-brief.md#integrations | Approved integration | "
                "MENUNGGU PERSETUJUAN | - |\n",
                encoding="utf-8",
            )
            current = build_manifest(project)
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "approve-conditional", str(project), "DEC-012"],
            ):
                with patch(
                    "builtins.input",
                    side_effect=[
                        current.fingerprint,
                        "APPROVE DEC-012",
                        "Project owner",
                    ],
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = WEB_PLAN_CLI.main()

            decision_log = (project / "15-decision-log.md").read_text(
                encoding="utf-8"
            )
            approval_state = get_approval_state(project)

        self.assertEqual(code, 0)
        self.assertIn("| DISETUJUI | Project owner |", decision_log)
        self.assertEqual(approval_state.state, "MISSING")

    def test_change_report_redacts_secret_in_path_for_json(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz0123456789"
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint)
            (project / secret).write_text("safe content", encoding="utf-8")
            stdout = io.StringIO()
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "changes", str(project), "--format", "json"],
            ):
                with contextlib.redirect_stdout(stdout):
                    code = WEB_PLAN_CLI.main()
        self.assertEqual(code, 1)
        self.assertNotIn(secret, stdout.getvalue())
        self.assertIn("[redacted]", stdout.getvalue())

    def test_displayed_paths_escape_control_characters(self):
        self.assertEqual(safe_display_path("notes\nhidden.md"), r"notes\x0ahidden.md")

    def test_privacy_cli_reports_redacted_tracked_files_without_index_changes(self):
        secret_name = "sk-abcdefghijklmnopqrstuvwxyz0123456789.md"
        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "project")
            (project / ".web-plan.json").write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "framework_version": "0.1.0-dev.1",
                        "tier": "Lite",
                        "privacy": {"mode": "local-only"},
                    }
                ),
                encoding="utf-8",
            )
            (project / secret_name).write_text("planning", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(project), "init", "-q"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(project), "add", secret_name],
                check=True,
                capture_output=True,
            )
            index = project / ".git" / "index"
            before_index = hashlib.sha256(index.read_bytes()).hexdigest()
            before_snapshot = snapshot(project)
            stdout = io.StringIO()
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "privacy", str(project), "--format", "json"],
            ):
                with contextlib.redirect_stdout(stdout):
                    code = WEB_PLAN_CLI.main()
            after_index = hashlib.sha256(index.read_bytes()).hexdigest()
            after_snapshot = snapshot(project)

        payload = json.loads(stdout.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload["tracked_files"], ["[redacted].md"])
        self.assertNotIn(secret_name, stdout.getvalue())
        self.assertEqual(before_index, after_index)
        self.assertEqual(before_snapshot, after_snapshot)


class MetadataV2CompatibilityTests(unittest.TestCase):
    def test_validator_accepts_v2_and_preserves_v1_support(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from web_plan_validator import validate_project

        with tempfile.TemporaryDirectory() as directory:
            project = create_v2_project(Path(directory) / "v2")
            v2_report = validate_project(project)
            metadata = json.loads((project / ".web-plan.json").read_text(encoding="utf-8"))
            metadata["schema_version"] = 1
            (project / ".web-plan.json").write_text(json.dumps(metadata), encoding="utf-8")
            v1_report = validate_project(project)
        unsupported = {
            "META-SCHEMA-UNSUPPORTED",
            "META-FIELD-INVALID",
        }
        self.assertTrue(
            unsupported.isdisjoint(finding.rule_id for finding in v2_report.findings)
        )
        self.assertTrue(
            unsupported.isdisjoint(finding.rule_id for finding in v1_report.findings)
        )


if __name__ == "__main__":
    unittest.main()
