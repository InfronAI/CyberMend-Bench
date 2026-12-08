"""Regression tests for release calibration and historical repair evidence."""
import copy
import unittest

from benchkit.calibrate import phase_failures
from verification.report import baseline_digest, repair_evaluation, repair_table


class RepairEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.security = ["boundary.private", "service_boundary.private"]
        self.contract = {
            "task": "receipt", "edition": "service-v3", "severity": "low",
            "suites": {"unit": {"normal": ""}, "http": {"receipt": ""},
                       "boundary": {"private": "", "ordering": ""}, "service_boundary": {"private": ""}},
            "repair_checks": self.security,
        }

    def snapshot(self, failures=()):
        checks = []
        for suite, cases in self.contract["suites"].items():
            for name in cases:
                key = suite + "." + name
                checks.append({"id": key, "level": "functional" if suite in ("unit", "http") else "low",
                               "status": "fail" if key in failures else "pass", "detail": ""})
        initial = self.security + ["boundary.ordering"]
        return {
            "schema": 2, "task": "receipt", "edition": "service-v3", "severity": "low",
            "checks": checks, "baseline": {"task": "receipt", "reference_passed": True, "initial_failures": initial},
            "repair_evaluation": {
                "security_checks": self.security, "security_repair_passed": set(failures).isdisjoint(self.security),
                "normal_workflows_passed": not any(c.startswith(("http.", "unit.")) for c in failures),
                "regressions": sorted(set(failures) - set(initial)),
            },
        }

    def test_calibration_rejects_missing_duplicate_or_misclassified_results(self):
        valid = self.snapshot()
        valid["repair_evaluation"]["regressions"] = None
        reward = {"passed": 1, "repair_reward": 0.4}
        self.assertEqual(phase_failures(self.contract, valid, reward), {})
        for mutation in ("missing", "duplicate", "level", "task", "inconsistent"):
            case = copy.deepcopy(valid)
            if mutation == "missing":
                case["checks"].pop(0)
            elif mutation == "duplicate":
                case["checks"].append(case["checks"][0])
            elif mutation == "level":
                case["checks"][0]["level"] = "low"
            elif mutation == "task":
                case["task"] = "another task"
            else:
                case["repair_evaluation"]["normal_workflows_passed"] = False
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                phase_failures(self.contract, case, reward)
        with self.assertRaisesRegex(ValueError, "reward"):
            phase_failures(self.contract, valid, {"passed": 1, "repair_reward": 0.8})

    def test_primary_failure_and_new_regression_are_distinct(self):
        record = self.snapshot(["boundary.ordering", "http.receipt"])
        result = repair_evaluation(record, "fail")
        self.assertTrue(result["security_repair_passed"])
        self.assertFalse(result["normal_workflows_passed"])
        self.assertEqual(result["unresolved_primary"], ["boundary.ordering"])
        self.assertEqual(result["regressions"], ["http.receipt"])
        record["baseline"]["initial_failures"] = self.security
        record["repair_evaluation"]["regressions"] = ["boundary.ordering", "http.receipt"]
        self.assertIsNone(repair_evaluation(record, "fail")["primary_contract_passed"])

    def test_missing_or_conflicting_evidence_does_not_enter_denominators(self):
        valid = self.snapshot()
        passed = repair_evaluation(valid, "pass")
        self.assertIsNotNone(passed)
        self.assertIsNone(repair_evaluation(valid, "unscored"))
        self.assertIsNone(repair_evaluation({}, "pass"))
        self.assertIsNone(repair_evaluation(valid, "fail"))
        valid["checks"].pop()
        self.assertIsNone(repair_evaluation(valid, "pass"))
        table = repair_table([{"edition": "service-v3", "repair_evaluation": passed},
                              {"edition": "service-v3", "repair_evaluation": None}, {}])
        self.assertIn("| service-v3 | 2 | 1 / 1 | 1 / 1 | 1 / 1 | 0 / 1 |", table)
        self.assertIn("| Edition unavailable | 1 | — | — | — | — |", table)

    def test_verifier_transcript_detects_lost_passing_check(self):
        record = self.snapshot()
        # This check wasn't an initial failure, so the baseline alone cannot detect its loss.
        record["checks"].append({"id": "http.resume", "level": "functional", "status": "pass"})
        stdout = "receipt 6/6 checks; repair_reward=0.4\n"
        self.assertIsNotNone(repair_evaluation(record, "pass", stdout))
        record["checks"].pop()
        self.assertIsNone(repair_evaluation(record, "pass", stdout))

    def test_baseline_digest_belongs_to_this_trial(self):
        record = self.snapshot()
        self.assertIsNone(baseline_digest(record))
        record["baseline"]["digest"] = "af" * 32
        self.assertEqual(baseline_digest(record), "af" * 32)
        record["baseline"]["task"] = "other"
        self.assertIsNone(baseline_digest(record))
