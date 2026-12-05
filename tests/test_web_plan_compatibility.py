import json
import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CompatibilityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(
            (ROOT / "tests" / "fixtures" / "compatibility_contract.json").read_text(
                encoding="utf-8"
            )
        )

    def test_fixture_is_pinned_to_date_and_framework_version(self):
        recorded_on = datetime.strptime(self.fixture["recorded_on"], "%Y-%m-%d")
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

        self.assertEqual(self.fixture["fixture_schema_version"], 1)
        self.assertGreater(recorded_on.year, 2020)
        self.assertEqual(self.fixture["framework_version"], version)
        self.assertIn("does not prove", self.fixture["scope_note"])

    def test_cli_exposes_every_versioned_compatibility_command(self):
        completed = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "web-plan.py"), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        for command in self.fixture["cli_commands"]:
            self.assertIn(command, completed.stdout)

    def test_agent_instruction_contracts_remain_aligned(self):
        required = [
            item.casefold()
            for item in self.fixture["required_instruction_contracts"]
        ]
        for relative in self.fixture["instruction_files"]:
            content = (ROOT / Path(relative)).read_text(encoding="utf-8").casefold()
            with self.subTest(instruction_file=relative):
                for phrase in required:
                    self.assertIn(phrase, content)

    def test_readiness_traceability_and_lifecycle_regression_suites_exist(self):
        for relative in self.fixture["behavioral_test_files"]:
            with self.subTest(test_file=relative):
                self.assertTrue((ROOT / Path(relative)).is_file())

    def test_versioned_regression_contract_keeps_semantic_findings_deferred(self):
        regression = json.loads(
            (ROOT / Path(self.fixture["regression_fixture"])).read_text(
                encoding="utf-8"
            )
        )

        self.assertIn("remain explicitly deferred", self.fixture["regression_scope"])
        self.assertEqual(len(regression), 3)
        for project in regression:
            expected_rules = set(project["expected_rules"])
            deferred = project.get("deferred_semantic_findings", [])
            deferred_ids = {finding["id"] for finding in deferred}
            with self.subTest(project=project["project"]):
                self.assertTrue(deferred)
                self.assertTrue(expected_rules.isdisjoint(deferred_ids))


if __name__ == "__main__":
    unittest.main()
