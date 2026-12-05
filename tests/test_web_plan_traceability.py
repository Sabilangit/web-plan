import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_traceability import (  # noqa: E402
    analyze_impact,
    analyze_traceability,
    format_impact_json,
)

CLI_SPEC = importlib.util.spec_from_file_location(
    "web_plan_traceability_cli", ROOT / "scripts" / "web-plan.py"
)
WEB_PLAN_CLI = importlib.util.module_from_spec(CLI_SPEC)
CLI_SPEC.loader.exec_module(WEB_PLAN_CLI)


def create_traceable_project(path):
    path.mkdir(parents=True, exist_ok=True)
    declarations = {
        "02-product-requirements.md": (
            "| REQ-01 | Account access | User | MUST | Sign in |\n"
            "| REQ-02 | Account recovery | User | MUST | Reset password |\n"
        ),
        "05-feature-specification.md": (
            "### `FEAT-01` — Sign in\n\n"
            "### `FEAT-02` — Account recovery\n"
        ),
        "04-user-flow.md": (
            "- **ID & Nama Alur:** `FLOW-01` — Sign in\n"
            "- **ID & Nama Alur:** `FLOW-02` — Recover account\n"
        ),
        "07-page-specification.md": (
            "| `PAGE-01` | `/login` | Login | Public | Sign in | `FEAT-01` |\n"
            "| `PAGE-02` | `/recover` | Recovery | Public | Reset | `FEAT-02` |\n"
        ),
        "10-database-schema.md": (
            "#### `DATA-01` — Table: users\n"
            "#### `DATA-02` — Table: recovery_tokens\n"
        ),
        "11-api-specification.md": (
            "| `API-01` | `POST /api/login` | Sign in | Public | Request | Response | Error |\n"
            "| `API-02` | `POST /api/recovery` | Recover | Public | Request | Response | Error |\n"
        ),
        "14-acceptance-criteria.md": (
            "| `AC-01` | `REQ-01` | `FEAT-01` | Sign in works | Success |\n"
            "| `AC-02` | `REQ-02` | `FEAT-02` | Recovery works | Success |\n"
        ),
    }
    for relative_path, content in declarations.items():
        (path / relative_path).write_text(content, encoding="utf-8")
    return path


def valid_graph():
    return {
        "schema_version": 1,
        "edges": [
            {
                "from": "REQ-01",
                "to": "FEAT-01",
                "relation": "implemented_by",
                "reason": "The feature implements the sign-in requirement.",
            },
            {
                "from": "REQ-01",
                "to": "AC-01",
                "relation": "verified_by",
                "reason": "The acceptance scenario verifies sign-in.",
            },
            {
                "from": "FEAT-01",
                "to": "FLOW-01",
                "relation": "realized_in",
                "reason": "The flow describes the feature journey.",
            },
            {
                "from": "FLOW-01",
                "to": "PAGE-01",
                "relation": "navigates_to",
                "reason": "The flow takes place on the login page.",
            },
            {
                "from": "FEAT-01",
                "to": "PAGE-01",
                "relation": "appears_on",
                "reason": "The login interface exposes the feature.",
            },
            {
                "from": "FEAT-01",
                "to": "DATA-01",
                "relation": "uses_data",
                "reason": "The feature reads the user record.",
            },
            {
                "from": "DATA-01",
                "to": "API-01",
                "relation": "exposed_by",
                "reason": "The endpoint reads the user record.",
            },
            {
                "from": "REQ-02",
                "to": "FEAT-02",
                "relation": "implemented_by",
                "reason": "The feature implements account recovery.",
            },
            {
                "from": "REQ-02",
                "to": "AC-02",
                "relation": "verified_by",
                "reason": "The scenario checks account recovery.",
            },
            {
                "from": "FEAT-02",
                "to": "FLOW-02",
                "relation": "realized_in",
                "reason": "The flow captures recovery steps.",
            },
            {
                "from": "FLOW-02",
                "to": "PAGE-02",
                "relation": "navigates_to",
                "reason": "The recovery flow uses the recovery page.",
            },
            {
                "from": "FEAT-02",
                "to": "PAGE-02",
                "relation": "appears_on",
                "reason": "The recovery page exposes the feature.",
            },
            {
                "from": "FEAT-02",
                "to": "DATA-02",
                "relation": "uses_data",
                "reason": "The feature creates a recovery token.",
            },
            {
                "from": "DATA-02",
                "to": "API-02",
                "relation": "exposed_by",
                "reason": "The recovery endpoint creates the token.",
            },
        ],
    }


def write_graph(project, graph):
    target = project / ".web-plan" / "traceability.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(graph), encoding="utf-8")
    return target


class TraceabilityTests(unittest.TestCase):
    def test_tier_ignored_documents_do_not_create_traceability_nodes(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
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
            skipped_documents = {
                "02-product-requirements.md": "| REQ-01 | Sample | User | MUST | ... |\n",
                "04-user-flow.md": "- **ID & Nama Alur:** `FLOW-01` — Sample\n",
                "05-feature-specification.md": "### `FEAT-01` — Sample\n",
                "10-database-schema.md": "#### `DATA-01` — Table: sample\n",
                "11-api-specification.md": "| `API-01` | `GET /sample` | Sample | Public | - | - | - |\n",
            }
            for name, body in skipped_documents.items():
                (project / name).write_text(
                    "- **Status:** `DILEWATI (TIDAK RELEVAN)`\n\n" + body,
                    encoding="utf-8",
                )
            (project / "07-page-specification.md").write_text(
                "- **Status:** `DISETUJUI`\n\n"
                "| `PAGE-01` | `/` | Home | Public | Main | - |\n",
                encoding="utf-8",
            )
            (project / "14-acceptance-criteria.md").write_text(
                "- **Status:** `DISETUJUI`\n\n"
                "| `AC-01` | - | - | Landing page loads | Success |\n",
                encoding="utf-8",
            )

            report = analyze_traceability(project)

        self.assertEqual({node.node_id for node in report.nodes}, {"PAGE-01", "AC-01"})

    def test_valid_graph_and_transitive_impact_include_reasons(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            write_graph(project, valid_graph())

            traceability = analyze_traceability(project)
            impact = analyze_impact(project, "REQ-01")
            json_output = format_impact_json(impact)

        self.assertEqual(traceability.state, "CLEAR")
        self.assertEqual(len(traceability.nodes), 14)
        self.assertEqual(len(traceability.edges), 14)
        self.assertEqual(impact.state, "CLEAR")
        self.assertEqual(
            set(impact.affected_ids),
            {"FEAT-01", "FLOW-01", "PAGE-01", "DATA-01", "API-01", "AC-01"},
        )
        self.assertIn("The endpoint reads the user record.", json_output)

    def test_missing_graph_requests_review_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            before = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }

            report = analyze_traceability(project)

            after = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }

        self.assertEqual(report.state, "NEEDS_REVIEW")
        self.assertIn(
            "TRACE-GRAPH-MISSING",
            {finding.rule_id for finding in report.findings},
        )
        self.assertEqual(before, after)

    def test_unknown_reference_and_wrong_relation_are_blockers(self):
        graph = {
            "schema_version": 1,
            "edges": [
                {
                    "from": "REQ-99",
                    "to": "FEAT-01",
                    "relation": "implemented_by",
                    "reason": "References a missing requirement.",
                },
                {
                    "from": "REQ-01",
                    "to": "FEAT-01",
                    "relation": "realized_in",
                    "reason": "The relation does not fit these ID types.",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            write_graph(project, graph)

            report = analyze_traceability(project)

        self.assertEqual(report.state, "BLOCKED")
        rules = {finding.rule_id for finding in report.findings}
        self.assertIn("TRACE-REFERENCE-UNKNOWN", rules)
        self.assertIn("TRACE-RELATION-MISMATCH", rules)

    def test_duplicate_node_ids_are_blockers_without_renumbering(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            requirements = project / "02-product-requirements.md"
            requirements.write_text(
                requirements.read_text(encoding="utf-8")
                + "| REQ-01 | Duplicate legacy ID | User | MUST | No renumber |\n",
                encoding="utf-8",
            )
            write_graph(project, valid_graph())

            report = analyze_traceability(project)

            content_after = requirements.read_text(encoding="utf-8")

        self.assertEqual(report.state, "BLOCKED")
        self.assertIn(
            "TRACE-DUPLICATE-ID",
            {finding.rule_id for finding in report.findings},
        )
        self.assertIn("REQ-01 | Duplicate legacy ID", content_after)
        self.assertNotIn("REQ-03", content_after)

    def test_empty_reason_is_invalid_and_secret_reason_is_redacted(self):
        secret = "sk-" + "a" * 24
        graph = {
            "schema_version": 1,
            "edges": [
                {
                    "from": "REQ-01",
                    "to": "FEAT-01",
                    "relation": "implemented_by",
                    "reason": f"The existing token is {secret}.\nAnother line.",
                },
                {
                    "from": "REQ-02",
                    "to": "FEAT-02",
                    "relation": "implemented_by",
                    "reason": "   ",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            write_graph(project, graph)

            report = analyze_traceability(project)
            output = json.dumps(report.to_dict(), ensure_ascii=False)

        self.assertEqual(report.state, "BLOCKED")
        self.assertNotIn(secret, output)
        self.assertIn("[redacted]", output)
        self.assertIn(r"\x0a", output)
        self.assertIn(
            "TRACE-EDGE-INVALID",
            {finding.rule_id for finding in report.findings},
        )

    def test_duplicate_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            target = project / ".web-plan" / "traceability.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('{"schema_version":1,"schema_version":1,"edges":[]}', encoding="utf-8")

            report = analyze_traceability(project)

        self.assertEqual(report.state, "BLOCKED")
        self.assertIn(
            "TRACE-GRAPH-INVALID",
            {finding.rule_id for finding in report.findings},
        )

    def test_graph_directory_symlink_is_rejected_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            project = create_traceable_project(base / "project")
            external = base / "external"
            external.mkdir()
            (external / "traceability.json").write_text(
                json.dumps(valid_graph()), encoding="utf-8"
            )
            try:
                (project / ".web-plan").symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Creating a directory symlink is unavailable.")

            report = analyze_traceability(project)

        self.assertEqual(report.state, "BLOCKED")
        self.assertIn(
            "TRACE-GRAPH-UNSAFE",
            {finding.rule_id for finding in report.findings},
        )

    def test_impact_for_unknown_id_is_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            write_graph(project, valid_graph())

            report = analyze_impact(project, "REQ-404")

        self.assertEqual(report.state, "BLOCKED")
        self.assertEqual(report.affected_ids, ())
        self.assertIn(
            "TRACE-IMPACT-SOURCE-MISSING",
            {finding.rule_id for finding in report.findings},
        )

    def test_traceability_cli_is_read_only_and_impact_cli_reports_downstream_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_traceable_project(Path(directory) / "project")
            write_graph(project, valid_graph())
            before = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }
            trace_stdout = io.StringIO()
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "traceability", str(project), "--format", "json"],
            ):
                with contextlib.redirect_stdout(trace_stdout):
                    trace_code = WEB_PLAN_CLI.main()
            impact_stdout = io.StringIO()
            with patch.object(
                sys,
                "argv",
                ["web-plan.py", "impact", str(project), "REQ-01", "--format", "json"],
            ):
                with contextlib.redirect_stdout(impact_stdout):
                    impact_code = WEB_PLAN_CLI.main()
            after = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }

        self.assertEqual(trace_code, 0)
        self.assertEqual(impact_code, 0)
        self.assertEqual(json.loads(trace_stdout.getvalue())["state"], "CLEAR")
        self.assertIn("API-01", json.loads(impact_stdout.getvalue())["affected_ids"])
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
