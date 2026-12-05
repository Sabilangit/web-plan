import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_integrity import build_manifest, write_approval  # noqa: E402
from web_plan_review import build_change_review, format_change_review_json  # noqa: E402


class ChangeReviewTests(unittest.TestCase):
    def create_project(self, root):
        root.mkdir()
        (root / ".web-plan.json").write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "framework_version": "0.1.0-dev.1",
                    "tier": "Full",
                    "privacy": {"mode": "private-git"},
                }
            ),
            encoding="utf-8",
        )
        declarations = {
            "02-product-requirements.md": "| REQ-01 | Account access | User | MUST | Sign in |\n",
            "05-feature-specification.md": "### `FEAT-01` — Sign in\n",
            "04-user-flow.md": "- **ID & Nama Alur:** `FLOW-01` — Sign in\n",
            "07-page-specification.md": "| `PAGE-01` | `/login` | Login | Public | Sign in | `FEAT-01` |\n",
            "10-database-schema.md": "#### `DATA-01` — Table: users\n",
            "11-api-specification.md": "| `API-01` | `POST /api/login` | Sign in | Public | Req | Res | Error |\n",
            "14-acceptance-criteria.md": "| `AC-01` | `REQ-01` | `FEAT-01` | Sign in works | Success |\n",
        }
        for name, content in declarations.items():
            (root / name).write_text(
                "# Planning document\n\n- **Status:** `DISETUJUI`\n\n" + content,
                encoding="utf-8",
            )
        shutil.copyfile(
            ROOT / "02-project-template" / "15-decision-log.md",
            root / "15-decision-log.md",
        )
        shutil.copyfile(
            ROOT / "02-project-template" / "16-change-log.md",
            root / "16-change-log.md",
        )
        graph = {
            "schema_version": 1,
            "edges": [
                {
                    "from": "REQ-01",
                    "to": "FEAT-01",
                    "relation": "implemented_by",
                    "reason": "The feature implements the requirement.",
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
                    "reason": "The flow uses the login page.",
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
                    "reason": "The endpoint exposes the data operation.",
                },
                {
                    "from": "REQ-01",
                    "to": "AC-01",
                    "relation": "verified_by",
                    "reason": "The acceptance scenario verifies the requirement.",
                },
            ],
        }
        graph_path = root / ".web-plan" / "traceability.json"
        graph_path.parent.mkdir()
        graph_path.write_text(json.dumps(graph), encoding="utf-8")
        return root

    def test_changed_requirement_explains_current_downstream_impact(self):
        with tempfile.TemporaryDirectory() as directory:
            project = self.create_project(Path(directory) / "project")
            write_approval(project, build_manifest(project).fingerprint)
            requirement = project / "02-product-requirements.md"
            requirement.write_text(
                requirement.read_text(encoding="utf-8")
                + "\nThe user may also reset their password.\n",
                encoding="utf-8",
            )

            report = build_change_review(project)
            payload = json.loads(format_change_review_json(report))

        impact = next(item for item in report.impacts if item.path == "02-product-requirements.md")
        self.assertEqual(report.approval_state, "STALE")
        self.assertTrue(report.baseline_available)
        self.assertEqual(impact.source_ids, ("REQ-01",))
        self.assertEqual(
            impact.affected_ids,
            ("AC-01", "API-01", "DATA-01", "FEAT-01", "FLOW-01", "PAGE-01", "REQ-01"),
        )
        self.assertEqual(impact.coverage, "PARTIAL")
        self.assertTrue(impact.relationships)
        self.assertIn("CHANGE-HISTORICAL-IDS-UNAVAILABLE", {f.rule_id for f in report.findings})
        self.assertEqual(payload["approval_state"], "STALE")

    def test_missing_approval_does_not_invent_a_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            project = self.create_project(Path(directory) / "project")

            report = build_change_review(project)

        self.assertFalse(report.baseline_available)
        self.assertEqual(report.approval_state, "MISSING")
        self.assertIn("CHANGE-BASELINE-UNAVAILABLE", {f.rule_id for f in report.findings})


if __name__ == "__main__":
    unittest.main()
