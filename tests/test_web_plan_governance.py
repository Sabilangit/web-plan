import hashlib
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

from web_plan_governance import (  # noqa: E402
    approve_conditional_declaration,
    collect_privacy_evidence,
    evaluate_conditional_requirement,
)
from web_plan_integrity import (  # noqa: E402
    IntegrityError,
    build_manifest,
    get_approval_state,
)
from web_plan_validator import validate_project  # noqa: E402


def v2_metadata(extensions=None):
    value = {
        "schema_version": 2,
        "framework_version": "0.1.0-dev.1",
        "tier": "Standard",
        "privacy": {"mode": "private-git"},
    }
    if extensions is not None:
        value["extensions"] = extensions
    return value


def declaration_row(
    state="triggered",
    approval="DISETUJUI",
    evidence="01-project-brief.md#integrations",
    reason="External provider is part of the approved scope.",
    approved_by="Pengguna",
):
    return (
        f"| DEC-012 | 11-api-specification.md | external_api_or_integration | "
        f"{state} | {evidence} | {reason} | {approval} | {approved_by} |"
    )


def write_conditional_log(project, rows=None):
    rows = rows or []
    table = [
        "| Decision ID | Document | Trigger | State | Evidence | Reason | Approval Status | Approved By |",
        "|---|---|---|---|---|---|---|---|",
        *rows,
    ]
    (project / "15-decision-log.md").write_text(
        "# 15 — Decision Log\n\n- **Status:** `DISETUJUI`\n\n"
        "## Conditional Requirements\n\n" + "\n".join(table) + "\n",
        encoding="utf-8",
    )


def legacy_declaration(
    evidence="01-project-brief.md#integrations",
    reason="External provider is part of the approved scope.",
    owner_approved=True,
):
    return {
        "document": "11-api-specification.md",
        "trigger": "external_api_or_integration",
        "evidence": evidence,
        "reason": reason,
        "owner_approved": owner_approved,
    }


class ConditionalGovernanceTests(unittest.TestCase):
    def test_missing_declaration_is_not_treated_as_not_triggered(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(project)
            result = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(result.state, "MISSING")
        self.assertIsNone(result.api_required)

    def test_explicit_approved_trigger_states_control_api_requirement(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(project, [declaration_row("triggered")])
            triggered = evaluate_conditional_requirement(project, v2_metadata())
            write_conditional_log(project, [declaration_row("not-triggered")])
            not_triggered = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(triggered.state, "TRIGGERED")
        self.assertTrue(triggered.api_required)
        self.assertEqual(not_triggered.state, "NOT_TRIGGERED")
        self.assertFalse(not_triggered.api_required)

    def test_pending_decision_is_review_required_not_implicitly_approved(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(
                project, [declaration_row("not-triggered", "MENUNGGU PERSETUJUAN", approved_by="-")]
            )
            result = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(result.state, "PENDING")
        self.assertIsNotNone(result.findings)
        self.assertEqual(result.findings[0].severity, "WARNING")

    def test_malformed_fields_or_unknown_trigger_are_blockers(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(project, [declaration_row(evidence=" \t ")])
            empty_evidence = evaluate_conditional_requirement(project, v2_metadata())
            write_conditional_log(
                project,
                [
                    declaration_row().replace(
                        "external_api_or_integration", "interpretation_of_prose"
                    )
                ],
            )
            unknown_trigger = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(empty_evidence.state, "INVALID")
        self.assertEqual(unknown_trigger.state, "INVALID")
        self.assertEqual(empty_evidence.findings[0].severity, "ERROR")

    def test_duplicate_rows_are_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(
                project, [declaration_row(), declaration_row().replace("DEC-012", "DEC-013")]
            )
            result = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(result.state, "INVALID")

    def test_legacy_only_signal_requires_markdown_reconciliation(self):
        metadata = v2_metadata(
            {"web_plan": {"conditional_requirements": [legacy_declaration()]}}
        )
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            result = evaluate_conditional_requirement(project, metadata)
        self.assertEqual(result.state, "LEGACY_ONLY")
        self.assertTrue(result.api_required)

    def test_matching_markdown_and_legacy_declarations_are_accepted(self):
        metadata = v2_metadata(
            {"web_plan": {"conditional_requirements": [legacy_declaration()]}}
        )
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(project, [declaration_row()])
            result = evaluate_conditional_requirement(project, metadata)
        self.assertEqual(result.state, "TRIGGERED")
        self.assertTrue(result.api_required)

    def test_markdown_and_legacy_conflict_is_blocked_without_silent_precedence(self):
        metadata = v2_metadata(
            {"web_plan": {"conditional_requirements": [legacy_declaration()]}}
        )
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            write_conditional_log(project, [declaration_row("not-triggered")])
            result = evaluate_conditional_requirement(project, metadata)
        self.assertEqual(result.state, "CONFLICT")
        self.assertTrue(result.api_required)
        self.assertEqual(result.findings[0].severity, "ERROR")

    def test_v2_validator_uses_markdown_conditional_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(v2_metadata()), encoding="utf-8"
            )
            write_conditional_log(project, [declaration_row()])
            report = validate_project(project)
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("TIER-REQUIRED-MISSING", rules)
        self.assertIn("11-api-specification.md", {finding.path for finding in report.findings})

    def test_prose_does_not_activate_conditional_requirement(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(v2_metadata()), encoding="utf-8"
            )
            (project / "01-project-brief.md").write_text(
                "The project might integrate with a provider later.", encoding="utf-8"
            )
            result = evaluate_conditional_requirement(project, v2_metadata())
        self.assertEqual(result.state, "MISSING")
        self.assertIsNone(result.api_required)

    def test_conditional_approval_updates_only_decision_and_preserves_line_endings(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(v2_metadata()), encoding="utf-8"
            )
            write_conditional_log(
                project,
                [
                    declaration_row(
                        state="triggered",
                        approval="MENUNGGU PERSETUJUAN",
                        approved_by="-",
                    )
                ],
            )
            decision_log = project / "15-decision-log.md"
            original = decision_log.read_bytes()
            decision_log.write_bytes(
                original.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            )
            before = build_manifest(project)

            approve_conditional_declaration(
                project,
                "DEC-012",
                before.fingerprint,
                approved_by="Project owner",
            )

            updated = decision_log.read_bytes()
            conditional = evaluate_conditional_requirement(project, v2_metadata())
            approval_state = get_approval_state(project)
            temp_files = list((project / ".web-plan" / "tmp").iterdir())

        self.assertIn(b"| DISETUJUI | Project owner |", updated)
        self.assertNotIn(b"\n", updated.replace(b"\r\n", b""))
        self.assertEqual(conditional.state, "TRIGGERED")
        self.assertTrue(conditional.api_required)
        self.assertEqual(approval_state.state, "MISSING")
        self.assertEqual(temp_files, [])

    def test_conditional_approval_rejects_changed_fingerprint_without_modifying_project(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(v2_metadata()), encoding="utf-8"
            )
            write_conditional_log(
                project,
                [
                    declaration_row(
                        approval="MENUNGGU PERSETUJUAN",
                        approved_by="-",
                    )
                ],
            )
            before = build_manifest(project)
            original_log = (project / "15-decision-log.md").read_bytes()

            with self.assertRaises(IntegrityError):
                approve_conditional_declaration(
                    project,
                    "DEC-012",
                    "sha256:" + "0" * 64,
                )

            self.assertEqual((project / "15-decision-log.md").read_bytes(), original_log)
            self.assertEqual(build_manifest(project).fingerprint, before.fingerprint)
            self.assertFalse((project / ".web-plan").exists())


class PrivacyEvidenceTests(unittest.TestCase):
    def test_git_unavailable_is_unknown_not_a_security_success(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("web_plan_governance.shutil.which", return_value=None):
                evidence = collect_privacy_evidence(Path(directory), "local-only")
        rules = {finding.rule_id for finding in evidence.findings}
        self.assertFalse(evidence.git_available)
        self.assertEqual(evidence.remote_visibility, "UNKNOWN")
        self.assertIn("PRIV-GIT-UNAVAILABLE", rules)
        self.assertIn("PRIV-REMOTE-UNKNOWN", rules)

    def test_tracked_local_only_files_are_reported_without_git_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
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
            index = project / ".git" / "index"
            before = hashlib.sha256(index.read_bytes()).hexdigest()
            evidence = collect_privacy_evidence(project, "local-only")
            after = hashlib.sha256(index.read_bytes()).hexdigest()
        self.assertEqual(evidence.tracked_files, ("brief.md",))
        self.assertEqual(before, after)
        self.assertEqual(evidence.remote_visibility, "UNKNOWN")
        self.assertIn(
            "PRIV-LOCAL-TRACKED",
            {finding.rule_id for finding in evidence.findings},
        )

    def test_remote_url_does_not_change_visibility_from_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            subprocess.run(
                ["git", "-C", str(project), "init", "-q"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(project),
                    "remote",
                    "add",
                    "origin",
                    "https://github.com/example/private-repo",
                ],
                check=True,
                capture_output=True,
            )
            evidence = collect_privacy_evidence(project, "private-git")
        self.assertEqual(evidence.remote_visibility, "UNKNOWN")
        self.assertIn(
            "PRIV-REMOTE-UNKNOWN",
            {finding.rule_id for finding in evidence.findings},
        )

    def test_tracked_paths_with_newlines_are_not_split_into_multiple_files(self):
        if os.name == "nt":
            self.skipTest("Windows does not permit newline characters in file names.")
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            name = "first\nsecond.md"
            (project / name).write_text("planning", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(project), "init", "-q"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["git", "-C", str(project), "add", name],
                check=True,
                capture_output=True,
            )

            evidence = collect_privacy_evidence(project, "local-only")

        self.assertEqual(evidence.tracked_files, (name,))


if __name__ == "__main__":
    unittest.main()
