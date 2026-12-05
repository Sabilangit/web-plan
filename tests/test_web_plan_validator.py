import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_validator import (  # noqa: E402
    DOCUMENT_FILES,
    TIER_MATRIX,
    format_json,
    format_text,
    validate_project,
)

CLI_SPEC = importlib.util.spec_from_file_location(
    "web_plan_cli", ROOT / "scripts" / "web-plan.py"
)
WEB_PLAN_CLI = importlib.util.module_from_spec(CLI_SPEC)
CLI_SPEC.loader.exec_module(WEB_PLAN_CLI)


def metadata_for(tier, extensions=None):
    metadata = {
        "schema_version": 1,
        "framework_version": "0.1.0-dev.1",
        "tier": tier,
        "privacy": {"mode": "private-git"},
    }
    if extensions is not None:
        metadata["extensions"] = extensions
    return metadata


def create_project(path, tier, include_documents=None, extensions=None):
    path.mkdir(parents=True, exist_ok=True)
    (path / ".web-plan.json").write_text(
        json.dumps(metadata_for(tier, extensions), ensure_ascii=False),
        encoding="utf-8",
    )
    requirements = TIER_MATRIX[tier]
    included = set(DOCUMENT_FILES) if include_documents is None else set(include_documents)
    statuses = {}
    for number, filename in DOCUMENT_FILES.items():
        if number not in included:
            continue
        requirement = requirements[number]
        status = "DISETUJUI"
        if requirement == "N/A" or requirement == "Optional":
            status = "DILEWATI (TIDAK RELEVAN)"
        if requirement == "Conditional":
            status = "DISETUJUI"
        (path / filename).write_text(
            f"# {number:02d}\n\n- **Status:** `{status}`\n\nIsi dokumen.\n",
            encoding="utf-8",
        )
        statuses[number] = status

    progress_dir = path / "progress"
    progress_dir.mkdir(exist_ok=True)
    rows = [
        "| No | Dokumen | Wajib di Tier Ini? | Status | Catatan Singkat |",
        "|---|---|---|---|---|",
    ]
    for number, filename in DOCUMENT_FILES.items():
        status = statuses.get(number, "BELUM DIISI")
        requirement = requirements[number]
        required_label = "Ya" if requirement == "Required" else "Tidak"
        rows.append(
            f"| {number:02d} | `{filename}` | {required_label} | `{status}` | - |"
        )
    (progress_dir / "PROGRESS.md").write_text(
        "# Progress\n\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )
    return path


def snapshot_tree(path):
    snapshot = {}
    for file_path in sorted(path.rglob("*")):
        if file_path.is_file() and not file_path.is_symlink():
            relative = file_path.relative_to(path).as_posix()
            snapshot[relative] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return snapshot


class TierMatrixTests(unittest.TestCase):
    def test_matrix_has_expected_counts(self):
        counts = {
            tier: {
                category: sum(1 for value in matrix.values() if value == category)
                for category in ("Required", "Optional", "Conditional", "N/A")
            }
            for tier, matrix in TIER_MATRIX.items()
        }
        self.assertEqual(
            counts["Lite"],
            {"Required": 8, "Optional": 6, "Conditional": 0, "N/A": 3},
        )
        self.assertEqual(
            counts["Standard"],
            {"Required": 16, "Optional": 0, "Conditional": 1, "N/A": 0},
        )
        self.assertEqual(
            counts["Full"],
            {"Required": 17, "Optional": 0, "Conditional": 0, "N/A": 0},
        )

    def test_missing_optional_and_na_documents_are_not_required(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite", include_documents=(1, 3, 6, 7, 8, 14, 15, 17))
            report = validate_project(project)
        self.assertNotIn(
            "TIER-REQUIRED-MISSING",
            {finding.rule_id for finding in report.findings},
        )
        self.assertEqual(report.exit_code, 0)

    def test_missing_required_document_blocks_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite", include_documents=(1, 3, 6, 7, 8, 14, 15))
            report = validate_project(project)
        findings = [finding for finding in report.findings if finding.rule_id == "TIER-REQUIRED-MISSING"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].path, "17-coding-handoff.md")
        self.assertEqual(report.exit_code, 1)

    def test_conditional_document_is_required_only_with_valid_declaration(self):
        declaration = {
            "document": "11-api-specification.md",
            "trigger": "external_api_or_integration",
            "evidence": "DEC-001",
            "reason": "An external payment integration was approved.",
            "owner_approved": True,
        }
        extensions = {"web_plan": {"conditional_requirements": [declaration]}}
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "standard"
            create_project(
                project,
                "Standard",
                include_documents=set(DOCUMENT_FILES) - {11},
                extensions=extensions,
            )
            report = validate_project(project)
        self.assertIn(
            "TIER-REQUIRED-MISSING",
            {finding.rule_id for finding in report.findings},
        )
        self.assertEqual(report.exit_code, 1)

    def test_conditional_prose_does_not_activate_requirement(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "standard"
            create_project(project, "Standard", include_documents=set(DOCUMENT_FILES) - {11})
            (project / "01-project-brief.md").write_text(
                "# Brief\n- **Status:** `DISETUJUI`\n\nWe might use an API later.\n",
                encoding="utf-8",
            )
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("TIER-CONDITIONAL-UNVERIFIED", rules)
        self.assertNotIn("TIER-REQUIRED-MISSING", rules)
        self.assertEqual(report.exit_code, 0)

    def test_whitespace_only_conditional_fields_are_rejected_by_schema_and_runtime(self):
        schema = json.loads(
            (ROOT / "schemas" / "web-plan-metadata.schema.json").read_text(
                encoding="utf-8"
            )
        )
        requirement = schema["$defs"]["conditionalRequirement"]["properties"]
        for field in ("evidence", "reason"):
            pattern = re.compile(requirement[field]["pattern"])
            self.assertEqual(requirement[field]["minLength"], 1)
            self.assertIsNone(pattern.search(""))
            self.assertIsNone(pattern.search(" \t "))
            self.assertIsNotNone(pattern.search(" DEC-001 "))

        for field in ("evidence", "reason"):
            for invalid_value in ("", " \t "):
                declaration = {
                    "document": "11-api-specification.md",
                    "trigger": "external_api_or_integration",
                    "evidence": "DEC-001",
                    "reason": "Approved integration",
                    "owner_approved": True,
                }
                declaration[field] = invalid_value
                with self.subTest(field=field, value=repr(invalid_value)):
                    with tempfile.TemporaryDirectory() as directory:
                        project = Path(directory) / "standard"
                        create_project(
                            project,
                            "Standard",
                            include_documents=set(DOCUMENT_FILES) - {11},
                            extensions={
                                "web_plan": {
                                    "conditional_requirements": [declaration]
                                }
                            },
                        )
                        report = validate_project(project)
                    rules = {finding.rule_id for finding in report.findings}
                    self.assertIn("TIER-CONDITIONAL-UNVERIFIED", rules)
                    self.assertNotIn("TIER-REQUIRED-MISSING", rules)


class MetadataTests(unittest.TestCase):
    def test_malformed_metadata_is_not_legacy(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text("{ invalid", encoding="utf-8")
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("META-JSON-INVALID", rules)
        self.assertNotIn("META-LEGACY", rules)
        self.assertFalse(report.legacy)
        self.assertEqual(report.exit_code, 2)

    def test_unsupported_schema_and_unknown_root_field_are_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            metadata = metadata_for("Lite")
            metadata["schema_version"] = 99
            metadata["privacy_mode"] = "local-only"
            (project / ".web-plan.json").write_text(json.dumps(metadata), encoding="utf-8")
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("META-SCHEMA-UNSUPPORTED", rules)
        self.assertIn("META-FIELD-UNKNOWN", rules)
        self.assertEqual(report.exit_code, 2)

    def test_extensions_allow_unknown_extension_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            metadata = metadata_for("Lite", {"custom_vendor": {"feature": True}})
            (project / ".web-plan.json").write_text(json.dumps(metadata), encoding="utf-8")
            report = validate_project(project)
        self.assertNotIn(
            "META-FIELD-UNKNOWN",
            {finding.rule_id for finding in report.findings},
        )

    def test_approval_accepts_only_the_known_fingerprint_field(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            metadata = metadata_for("Lite")
            metadata["approval"] = {"approved_at": "2026-12-05"}
            (project / ".web-plan.json").write_text(json.dumps(metadata), encoding="utf-8")
            report = validate_project(project)
        self.assertIn(
            "META-FIELD-UNKNOWN",
            {finding.rule_id for finding in report.findings},
        )
        self.assertEqual(report.exit_code, 2)

    def test_semver_rejects_leading_zero_in_numeric_prerelease(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            metadata = metadata_for("Lite")
            metadata["framework_version"] = "0.1.0-dev.01"
            (project / ".web-plan.json").write_text(json.dumps(metadata), encoding="utf-8")
            report = validate_project(project)
        self.assertIn(
            "META-FIELD-INVALID",
            {finding.rule_id for finding in report.findings},
        )
        self.assertEqual(report.exit_code, 2)

    def test_legacy_project_can_be_inspected_without_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            create_project(project, "Lite")
            (project / ".web-plan.json").unlink()
            before = snapshot_tree(project)
            report = validate_project(project, tier_override="Lite")
            after = snapshot_tree(project)
        self.assertTrue(report.legacy)
        self.assertEqual(before, after)
        self.assertIn("META-LEGACY", {finding.rule_id for finding in report.findings})


class SafetyAndReportingTests(unittest.TestCase):
    def test_invalid_status_and_placeholder_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite")
            (project / "01-project-brief.md").write_text(
                "# Brief\n- **Status:** `APPROVED`\n- **Nama website/app:** ...\n",
                encoding="utf-8",
            )
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("DOC-STATUS-INVALID", rules)
        self.assertIn("DOC-PLACEHOLDER", rules)
        self.assertEqual(report.exit_code, 1)

    def test_secret_values_are_redacted_from_all_reports(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz0123456789"
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(metadata_for("Lite")),
                encoding="utf-8",
            )
            (project / secret).write_text(f"API_KEY={secret}\n", encoding="utf-8")
            report = validate_project(project)
            text = format_text(report)
            rendered_json = format_json(report)
        self.assertIn("SEC-SECRET-HIGH-CONFIDENCE", text)
        self.assertNotIn(secret, text)
        self.assertNotIn(secret, rendered_json)
        self.assertEqual(report.exit_code, 1)

    def test_credential_markers_without_secret_material_are_warnings(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite")
            (project / "notes.md").write_text(
                "-----BEGIN PRIVATE KEY-----\nAKIAABCDEFGHIJKLMNOP\n",
                encoding="utf-8",
            )
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("SEC-SECRET-INDICATOR", rules)
        self.assertNotIn("SEC-SECRET-HIGH-CONFIDENCE", rules)
        self.assertEqual(report.exit_code, 0)

    def test_private_key_block_is_blocking_and_redacted(self):
        key_body = "A" * 64
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite")
            (project / "notes.md").write_text(
                "-----BEGIN PRIVATE KEY-----\n"
                + key_body
                + "\n-----END PRIVATE KEY-----\n",
                encoding="utf-8",
            )
            report = validate_project(project)
            output = format_text(report)
        self.assertIn("SEC-SECRET-HIGH-CONFIDENCE", output)
        self.assertNotIn(key_body, output)
        self.assertEqual(report.exit_code, 1)

    def test_secret_values_are_redacted_from_scan_errors(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz0123456789"
        original_read_text = Path.read_text

        def read_text(path, *args, **kwargs):
            if path.name == "notes.md":
                raise OSError(secret)
            return original_read_text(path, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "lite"
            create_project(project, "Lite")
            (project / "notes.md").write_text("content", encoding="utf-8")
            with patch.object(Path, "read_text", read_text):
                report = validate_project(project)
            text = format_text(report)
            rendered_json = format_json(report)
        self.assertIn("SEC-SCAN-SKIPPED", text)
        self.assertNotIn(secret, text)
        self.assertNotIn(secret, rendered_json)

    def test_cli_operational_errors_do_not_echo_secret_values(self):
        secret = "sk-abcdefghijklmnopqrstuvwxyz0123456789"
        stderr = io.StringIO()
        with patch.object(sys, "argv", ["web-plan.py", "validate", "."]):
            with patch.object(WEB_PLAN_CLI, "validate_project", side_effect=OSError(secret)):
                with contextlib.redirect_stderr(stderr):
                    exit_code = WEB_PLAN_CLI.main()
        self.assertEqual(exit_code, 3)
        self.assertIn("Validator error", stderr.getvalue())
        self.assertNotIn(secret, stderr.getvalue())

    def test_git_unavailable_is_a_warning_not_a_success_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            create_project(project, "Lite")
            (project / ".web-plan.json").unlink()
            with patch("web_plan_validator.shutil.which", return_value=None):
                report = validate_project(project, tier_override="Lite", privacy_mode_override="local-only")
        finding = next(
            finding for finding in report.findings if finding.rule_id == "PRIV-GIT-UNAVAILABLE"
        )
        self.assertEqual(finding.severity, "WARNING")
        self.assertEqual(report.exit_code, 0)

    def test_json_and_text_outputs_have_explicit_result(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            report = validate_project(project)
        self.assertEqual(json.loads(format_json(report))["exit_code"], report.exit_code)
        self.assertIn("Web Plan Validator", format_text(report))
        self.assertIn("Exit code:", format_text(report))

    def test_regression_examples_keep_expected_findings_and_are_unchanged(self):
        fixtures = json.loads(
            (ROOT / "tests" / "fixtures" / "regression_examples.json").read_text(
                encoding="utf-8"
            )
        )
        before = {
            fixture["project"]: snapshot_tree(ROOT / fixture["project"])
            for fixture in fixtures
        }
        reports = {}
        for fixture in fixtures:
            report = validate_project(
                ROOT / fixture["project"],
                tier_override=fixture["tier"],
                privacy_mode_override="local-only",
            )
            reports[fixture["project"]] = report
            actual_rules = {finding.rule_id for finding in report.findings}
            deferred = fixture.get("deferred_semantic_findings", [])
            self.assertTrue(deferred, f"Deferred findings missing for {fixture['project']}")
            self.assertTrue(
                set(fixture["expected_rules"]).issubset(actual_rules),
                f"Expected regression rules missing for {fixture['project']}: "
                f"{set(fixture['expected_rules']) - actual_rules}",
            )
            deferred_ids = {finding["id"] for finding in deferred}
            self.assertTrue(deferred_ids.isdisjoint(fixture["expected_rules"]))
            for finding in deferred:
                for evidence_path in finding["evidence_files"]:
                    self.assertTrue((ROOT / evidence_path).is_file(), evidence_path)
            self.assertEqual(report.tier, fixture["tier"])
        after = {
            fixture["project"]: snapshot_tree(ROOT / fixture["project"])
            for fixture in fixtures
        }
        self.assertEqual(before, after)
        self.assertTrue(reports["examples/kelaskita"].legacy)


if __name__ == "__main__":
    unittest.main()
