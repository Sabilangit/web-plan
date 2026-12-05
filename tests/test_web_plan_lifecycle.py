import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from web_plan_lifecycle import inspect_lifecycle  # noqa: E402


DECISION_HEADERS = (
    "| Event ID | Decision ID | Date | From | To | Context | Reason | Sources | Impact | Approval Evidence |",
    "|---|---|---|---|---|---|---|---|---|---|",
)
CHANGE_HEADERS = (
    "| Change ID | Created | Summary | Source Files |",
    "|---|---|---|---|",
)
CHANGE_EVENT_HEADERS = (
    "| Event ID | Change ID | Date | From | To | Reason / Evidence | Decision ID |",
    "|---|---|---|---|---|---|---|",
)


def create_project(path):
    path.mkdir(parents=True)
    shutil.copyfile(
        ROOT / "02-project-template" / "15-decision-log.md",
        path / "15-decision-log.md",
    )
    shutil.copyfile(
        ROOT / "02-project-template" / "16-change-log.md",
        path / "16-change-log.md",
    )
    return path


class LifecycleTests(unittest.TestCase):
    def test_empty_template_lifecycle_is_clear(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory) / "project")

            report = inspect_lifecycle(project, "Standard")

        self.assertEqual(report.state, "CLEAR")
        self.assertEqual(report.findings, ())

    def test_valid_decision_and_change_event_histories_are_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory) / "project")
            decision_rows = [
                "| DE-001 | DEC-001 | 2026-12-01 | - | PROPOSED | Login scope | Initial proposal | 01-project-brief.md | 02-product-requirements.md | - |",
                "| DE-002 | DEC-001 | 2026-12-02 | PROPOSED | UNDER_REVIEW | Login scope | Review requested | 01-project-brief.md | 02-product-requirements.md | - |",
                "| DE-003 | DEC-001 | 2026-12-03 | UNDER_REVIEW | APPROVED | Login scope | User confirmed | 01-project-brief.md | 02-product-requirements.md | Explicit user approval 2026-12-03 |",
            ]
            decision_text = (
                "# Decisions\n\n## Decision Lifecycle\n\n"
                + "\n".join(DECISION_HEADERS + tuple(decision_rows))
                + "\n"
            )
            (project / "15-decision-log.md").write_text(decision_text, encoding="utf-8")
            change_text = (
                "# Changes\n\n## Change Requests\n\n"
                + "\n".join(CHANGE_HEADERS)
                + "\n| CR-001 | 2026-12-01 | Add recovery flow | 02-product-requirements.md |\n"
                + "\n## Change Request Events\n\n"
                + "\n".join(CHANGE_EVENT_HEADERS)
                + "\n| CE-001 | CR-001 | 2026-12-01 | - | PROPOSED | Initial request | - |\n"
                + "| CE-002 | CR-001 | 2026-12-02 | PROPOSED | UNDER_REVIEW | Impact reviewed | - |\n"
                + "| CE-003 | CR-001 | 2026-12-03 | UNDER_REVIEW | APPROVED | DEC-001 approved | DEC-001 |\n"
                + "| CE-004 | CR-001 | 2026-12-04 | APPROVED | APPLIED | Updated requirements and flow | DEC-001 |\n"
                + "| CE-005 | CR-001 | 2026-12-05 | APPLIED | CLOSED | Verification recorded | DEC-001 |\n"
            )
            (project / "16-change-log.md").write_text(change_text, encoding="utf-8")

            report = inspect_lifecycle(project, "Standard")

        self.assertEqual(report.state, "CLEAR")
        self.assertEqual(report.decisions, {"DEC-001": "APPROVED"})
        self.assertEqual(report.changes, {"CR-001": "CLOSED"})

    def test_illegal_transition_and_missing_approval_evidence_block(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory) / "project")
            (project / "15-decision-log.md").write_text(
                "# Decisions\n\n## Decision Lifecycle\n\n"
                + "\n".join(DECISION_HEADERS)
                + "\n| DE-001 | DEC-001 | 2026-12-01 | - | PROPOSED | Scope | Initial | 01-project-brief.md | 02-product-requirements.md | - |\n"
                + "| DE-002 | DEC-001 | 2026-12-02 | PROPOSED | APPROVED | Scope | Approved | 01-project-brief.md | 02-product-requirements.md | - |\n",
                encoding="utf-8",
            )

            report = inspect_lifecycle(project, "Lite")

        self.assertEqual(report.state, "BLOCKED")
        self.assertIn(
            "DECISION-TRANSITION-INVALID",
            {finding.rule_id for finding in report.findings},
        )

    def test_unresolved_request_requires_review_and_missing_legacy_tables_are_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory) / "project")
            (project / "15-decision-log.md").write_text(
                "# Legacy decisions\n",
                encoding="utf-8",
            )
            change_text = (
                "# Changes\n\n## Change Requests\n\n"
                + "\n".join(CHANGE_HEADERS)
                + "\n| CR-014 | 2026-12-01 | Review search scope | 02-product-requirements.md |\n"
                + "\n## Change Request Events\n\n"
                + "\n".join(CHANGE_EVENT_HEADERS)
                + "\n| CE-014 | CR-014 | 2026-12-01 | - | PROPOSED | Initial request | - |\n"
            )
            (project / "16-change-log.md").write_text(change_text, encoding="utf-8")

            report = inspect_lifecycle(project, "Standard")

        self.assertEqual(report.state, "NEEDS_REVIEW")
        self.assertIn("CHANGE-OPEN", {finding.rule_id for finding in report.findings})
        self.assertIn(
            "DECISION-LIFECYCLE-MISSING",
            {finding.rule_id for finding in report.findings},
        )


if __name__ == "__main__":
    unittest.main()
