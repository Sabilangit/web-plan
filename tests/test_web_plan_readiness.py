import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_integrity import acknowledge_finding, build_manifest, write_approval  # noqa: E402
from web_plan_readiness import TraceabilityAssessment, evaluate_readiness  # noqa: E402
from web_plan_validator import DOCUMENT_FILES, TIER_MATRIX  # noqa: E402


def create_ready_lite_project(path):
    path.mkdir(parents=True, exist_ok=True)
    (path / ".web-plan.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "framework_version": "0.1.0-dev.1",
                "tier": "Lite",
                "privacy": {"mode": "public-git"},
            }
        ),
        encoding="utf-8",
    )
    for number, requirement in TIER_MATRIX["Lite"].items():
        if requirement == "Required":
            content = (
                "# Approved planning document\n\n"
                "- **Status:** `DISETUJUI`\n\n"
                "The user-approved specification is recorded here.\n"
            )
            if number == 15:
                content += (
                    "\n## Decision Lifecycle\n\n"
                    "| Event ID | Decision ID | Date | From | To | Context | Reason | Sources | Impact | Approval Evidence |\n"
                    "|---|---|---|---|---|---|---|---|---|---|\n"
                )
            (path / DOCUMENT_FILES[number]).write_text(content, encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(path), "init", "-q"],
        check=True,
        capture_output=True,
    )
    return path


class ReadinessTests(unittest.TestCase):
    def test_malformed_metadata_is_reported_as_blocked_not_raised(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                '{"schema_version":2,"schema_version":2}', encoding="utf-8"
            )

            report = evaluate_readiness(project)

        self.assertEqual(report.state, "BLOCKED")
        self.assertIn(
            "META-JSON-INVALID",
            {finding.rule_id for finding in report.findings},
        )

    def test_missing_traceability_graph_requires_review(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_ready_lite_project(Path(directory) / "project")
            (project / "02-product-requirements.md").write_text(
                "- **Status:** `DISETUJUI`\n\n"
                "| REQ-01 | Account access | User | MUST | Sign in |\n",
                encoding="utf-8",
            )
            current = build_manifest(project)
            write_approval(project, current.fingerprint)
            acknowledge_finding(
                project,
                expected_fingerprint=current.fingerprint,
                finding_id="PRIV-REMOTE-UNKNOWN",
            )

            without_provider = evaluate_readiness(project)
            with_clear_provider = evaluate_readiness(
                project,
                traceability_provider=lambda _: TraceabilityAssessment("CLEAR"),
            )

        self.assertEqual(without_provider.state, "NEEDS REVIEW")
        self.assertIn(
            "TRACE-GRAPH-MISSING",
            {finding.rule_id for finding in without_provider.findings},
        )
        self.assertEqual(with_clear_provider.state, "READY")
        privacy_finding = next(
            finding
            for finding in with_clear_provider.findings
            if finding.rule_id == "PRIV-REMOTE-UNKNOWN"
        )
        self.assertEqual(privacy_finding.severity, "ACKNOWLEDGED")
        self.assertEqual(with_clear_provider.privacy["remote_visibility"], "UNKNOWN")

    def test_valid_traceability_graph_integrates_with_readiness(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_ready_lite_project(Path(directory) / "project")
            (project / "02-product-requirements.md").write_text(
                "- **Status:** `DISETUJUI`\n\n"
                "| REQ-01 | Account access | User | MUST | Sign in |\n",
                encoding="utf-8",
            )
            (project / "05-feature-specification.md").write_text(
                "- **Status:** `DISETUJUI`\n\n"
                "### `FEAT-01` — Sign in\n",
                encoding="utf-8",
            )
            graph_path = project / ".web-plan" / "traceability.json"
            graph_path.parent.mkdir(parents=True)
            graph_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "edges": [
                            {
                                "from": "REQ-01",
                                "to": "FEAT-01",
                                "relation": "implemented_by",
                                "reason": "The feature implements the requirement.",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            manifest = build_manifest(project)
            write_approval(project, manifest.fingerprint)
            acknowledge_finding(
                project,
                manifest.fingerprint,
                "PRIV-REMOTE-UNKNOWN",
            )

            report = evaluate_readiness(project)

        self.assertEqual(report.state, "READY")
        self.assertEqual(report.traceability_state, "CLEAR")

    def test_conditional_trigger_makes_api_specification_required(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / ".web-plan.json").write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "framework_version": "0.1.0-dev.1",
                        "tier": "Standard",
                        "privacy": {"mode": "private-git"},
                    }
                ),
                encoding="utf-8",
            )
            (project / "15-decision-log.md").write_text(
                "# Decision log\n\n"
                "## Conditional Requirements\n\n"
                "| Decision ID | Document | Trigger | State | Evidence | Reason | "
                "Approval Status | Approved By |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| DEC-012 | 11-api-specification.md | external_api_or_integration | "
                "triggered | 01-project-brief.md#integrations | Approved provider "
                "integration | DISETUJUI | Pengguna |\n",
                encoding="utf-8",
            )

            report = evaluate_readiness(project)

        api_missing = [
            finding
            for finding in report.findings
            if finding.rule_id == "TIER-REQUIRED-MISSING"
            and finding.path == "11-api-specification.md"
        ]
        self.assertTrue(api_missing)
        self.assertEqual(report.conditional_state, "TRIGGERED")
        self.assertEqual(report.state, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
