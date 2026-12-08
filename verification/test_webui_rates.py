import unittest

from webui.rates import empty_rates, record_trial


def check(key, level, status, **fields):
    return {"id": key, "level": level, "status": status, **fields}


class TrialRatesTests(unittest.TestCase):
    def test_strict_includes_original_contract_and_split_denominators_exclude_absence(self):
        checks = [check("repair", "low", "pass"), check("primary", "high", "fail"),
                  check("normal", "functional", "pass", impact_level="medium")]
        rates = empty_rates()
        record_trial(rates, "fail", checks, {}, {"security_checks": ["repair"]})
        strict = rates["thresholds"]["all"]
        self.assertEqual([strict["overall"]["fail"], strict["security"]["pass"], strict["business"]["pass"]], [1, 1, 1])
        high = rates["thresholds"]["high"]
        self.assertEqual([high["overall"]["fail"], high["security"]["absent"], high["business"]["absent"]], [1, 1, 1])
        self.assertEqual(rates["thresholds"]["critical"]["overall"]["absent"], 1)

    def test_unknown_evidence_and_missing_baseline(self):
        rates = empty_rates()
        record_trial(rates, "fail", [check("normal", "functional", "unknown")], {}, None)
        record_trial(rates, "pass", [], {}, None)
        record_trial(rates, "unfinished", [], {}, None)
        strict = rates["thresholds"]["all"]
        self.assertEqual(strict["business"]["unknown"], 2)
        self.assertEqual(strict["security"]["unknown"], 2)
        self.assertEqual(rates["regressions"]["decided"], 0)

    def test_new_failure_requires_passing_baseline_and_counts_once(self):
        snapshot = {"task":"example", "baseline":{"task":"example", "digest":"af"*32, "reference_passed":True}}
        rates = empty_rates()
        for baseline in ("pass", "fail"):
            checks = [check(key, "functional", "fail", impact_level="medium", baseline_status=baseline)
                      for key in ("a", "b")]
            record_trial(rates, "fail", checks, snapshot, None)
        self.assertEqual(rates["regressions"], {"affected":1, "decided":2})
        self.assertEqual(rates["thresholds"]["all"]["business"]["fail"], 2)
