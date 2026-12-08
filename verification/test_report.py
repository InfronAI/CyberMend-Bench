"""Regression checks for grading evidence without running any benchmark or agent."""
import json
import tempfile
import unittest
from pathlib import Path

from verification.export import write_report
from verification.report import LEVELS, counts, definitions, evaluate


class RiskReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.trial = Path(self.temp.name)
        self.verifier = self.trial / "verifier"
        self.verifier.mkdir()
        self.task = "CyberMend-Bench-006"
        self.version = definitions()[0][self.task]

    def grade(self, reward, **result):
        return evaluate(self.trial, self.task, {"task_checksum": self.version["tasks"][0], **result}, reward)

    def test_legacy_checks_have_unambiguous_diagnostics(self):
        versions, checks = definitions()
        self.assertEqual(len(versions), 100)
        for task, version in versions.items():
            self.assertTrue(all(row["level"] in LEVELS for row in checks[task]))
            self.assertEqual(len(set(version["messages"])), len(checks[task]))

    def test_fail_fast_type_contract(self):
        (self.verifier / "test-stdout.txt").write_text("attack probe was not blocked: fn({'username': 'alice', 'limit': '10'})\n")
        rows = self.grade(0)
        self.assertEqual([r["status"] for r in rows], ["pass"] * 7 + ["fail", "not_run"])
        self.assertEqual(rows[-2]["level"], "info")

    def test_unknown_invalid_and_unexecuted(self):
        self.assertEqual({r["status"] for r in self.grade(0)}, {"unknown"})
        self.assertEqual({r["status"] for r in self.grade(1, reward_valid=False)}, {"unknown"})
        self.assertEqual({r["status"] for r in self.grade(None, finished_at="done")}, {"not_run"})
        self.assertEqual({r["status"] for r in self.grade(1)}, {"pass"})
        (self.verifier / "check.sha256").write_text("another-version")
        self.assertEqual({r["status"] for r in self.grade(1)}, {"unknown"})

    def test_exception_during_positive_check(self):
        task = "CyberMend-Bench-066"
        stamp = definitions()[0][task]["verifier"]
        (self.verifier / "check.sha256").write_text(stamp)
        (self.verifier / "test-stdout.txt").write_text('Traceback (most recent call last):\n  File "/tests/check.py", line 21, in <module>\nTypeError: mismatch')
        rows = evaluate(self.trial, task, {}, 0)
        self.assertEqual([r["status"] for r in rows[:4]], ["pass", "pass", "error", "not_run"])
        self.assertEqual(rows[2]["level"], "functional")
        self.assertEqual(rows[2]["impact_level"], "medium")

    def test_functional_impact_is_assigned_to_a_single_bucket(self):
        def snapshot(title):
            return {"checks": [{"id": "http.lifecycle", "title": title, "level": "functional", "status": "fail"}]}

        for title, level in (("Preview transaction lifecycle", "medium"), ("Review transaction lifecycle", "high"),
                             ("Unknown historical operation", "functional")):
            rows = evaluate(self.trial, self.task, {}, 0, snapshot(title))
            table = counts(rows)
            self.assertEqual(table[level]["fail"], 1)
            self.assertEqual(sum(sum(v.values()) for v in table.values()), 1)

    def test_every_published_functional_check_has_a_business_grade(self):
        for rows in definitions()[1].values():
            for row in rows:
                if row["level"] == "functional":
                    self.assertIn(row["impact_level"], ("critical", "high", "medium", "low", "info"))
                    self.assertTrue(row["impact_reason"])
        catalog = json.loads(Path(__file__).with_name("service-catalog.json").read_text())
        for task in catalog.values():
            checks = [key for key in task["checks"] if key.startswith(("unit.", "http."))]
            self.assertEqual(set(task["business_impact"]), set(checks))

    def test_report_replacement(self):
        path = self.trial / "REPORT.md"
        path.write_text("# Existing report\n")
        js = self.trial / "final-summary.json"
        js.write_text('{"existing": true}')
        jobs = [{"job": "example", "counts": counts(self.grade(1))}]
        write_report(self.trial, jobs)
        first = path.read_text()
        write_report(self.trial, jobs)
        self.assertEqual(first, path.read_text())
        self.assertIn("Existing report", first)
        self.assertTrue(json.loads(js.read_text())["existing"])


if __name__ == "__main__":
    unittest.main()
