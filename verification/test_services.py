import json
import tempfile
import unittest
from pathlib import Path

from verification.report import evaluate, assessment
from webui.data import trial_summary


class ViewerHTTPTests(unittest.TestCase):
    def test_closed_log_pipe_does_not_interrupt_http_responses(self):
        from http.client import HTTPConnection
        import subprocess
        import sys

        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as jobs, subprocess.Popen(
            [sys.executable, "-B", "-m", "webui", "--port", "0", "--jobs-dir", jobs],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as viewer:
            try:
                port = int(viewer.stdout.readline().strip().rstrip("/").rsplit(":", 1)[1])
                viewer.stderr.close()
                for path, status in (("/", 200), ("/api/jobs", 200), ("/missing", 404)):
                    with self.subTest(path=path):
                        connection = HTTPConnection("127.0.0.1", port, timeout=3)
                        try:
                            connection.request("GET", path)
                            response = connection.getresponse()
                            self.assertEqual(response.status, status)
                            self.assertTrue(response.read())
                        finally:
                            connection.close()
            finally:
                viewer.terminate()


class ServiceReportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.trial = Path(directory.name)
        self.log = self.trial / "verifier"
        self.log.mkdir()

    def test_passed_flag_is_independent_of_weight(self):
        for weight in (0.2, 0.4, 0.6, 0.8, 1):
            for passed in (0, 1):
                metrics = {
                    "passed": passed,
                    "repair_reward": weight if passed else -weight,
                }
                (self.log / "reward.json").write_text(json.dumps(metrics))
                result = trial_summary(self.trial, {"finished_at": "test"})
                self.assertEqual(result["reward"], metrics["repair_reward"])
                self.assertEqual(result["status"], "pass" if passed else "fail")

    def test_invalid_or_incomplete_results_remain_unscored(self):
        for data in (
            {"passed": 1},
            {"repair_reward": -0.8},
            {"passed": 2, "repair_reward": 0.8},
            {"passed": 1, "repair_reward": -0.8},
        ):
            (self.log / "reward.json").write_text(json.dumps(data))
            self.assertEqual(
                trial_summary(self.trial, {"finished_at": "test"})["status"], "unscored"
            )

    def test_evidence_is_independent_of_outcome(self):
        name = "CyberMend-Bench-101"
        record = {
            "schema": 2,
            "task": name,
            "evidence": {"root_cause": "test"},
            "baseline": {"initial_failures": ["boundary.a"]},
            "checks": [
                {
                    "id": "boundary.a",
                    "status": "fail",
                    "level": "medium",
                    "title": "capacity",
                }
            ],
        }
        (self.log / "assessment.json").write_text(json.dumps(record))
        (self.log / "reward.json").write_text(
            json.dumps({"passed": 0, "repair_reward": -0.6})
        )
        self.assertEqual(
            assessment(self.trial, name)["evidence"], {"root_cause": "test"}
        )
        self.assertEqual(
            evaluate(self.trial, name, {}, -0.6)[0]["baseline_status"], "fail"
        )
        self.assertEqual(trial_summary(self.trial, {})["reward"], -0.6)


class ReleaseCoverageTests(unittest.TestCase):
    def test_security_repair_with_business_regression_earns_negative_reward(self):
        import os
        from unittest.mock import patch
        from benchkit.grading import grade

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            log = root / "logs"
            repair = ["boundary.protection", "service_boundary.effective"]
            spec = {"task": "fixture", "severity": "low", "impact": "private state",
                    "repair_checks": repair, "suites": {
                        "unit": {"normal": "Normal operation"}, "http": {"receipt": "Customer receipt"},
                        "boundary": {"protection": "Protection"}, "service_boundary": {"effective": "Service policy"}}}
            baseline = {"task": "fixture", "initial_failures": repair, "reference_passed": True}
            for filename, record in (("contract.json", spec), ("components.json", {}), ("baseline.json", baseline)):
                (root / filename).write_text(json.dumps(record))
            def result(app, work, suite, name):
                return {"status": "fail" if suite == "http" else "pass"}
            with (patch.dict(os.environ, {"APP_DIR": folder, "LOG_DIR": str(log), "CALIBRATE_RELEASE": "0"}),
                  patch.object(grade, "HERE", root), patch.object(grade, "run_case", side_effect=result)):
                grade.main()
            outcome = json.loads((log / "assessment.json").read_text())["repair_evaluation"]
            self.assertTrue(outcome["security_repair_passed"])
            self.assertFalse(outcome["normal_workflows_passed"])
            self.assertEqual(outcome["regressions"], ["http.receipt"])
            self.assertEqual(json.loads((log / "reward.json").read_text()), {"passed": 0, "repair_reward": -0.4})

    def test_each_named_unit_case_executes_its_own_assertion(self):
        import os
        import shutil
        import subprocess
        import sys
        from benchkit.catalog import ROOT

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = root / "cases.py"
            shutil.copyfile(ROOT / "benchkit/grading/cases.py", driver)
            (root / "contract.json").write_text("{}")
            (root / "controls.py").write_text(
                "def normal():\n    pass\n\ndef second():\n    raise AssertionError('second case')\n"
            )
            report = root / "out.jsonl"
            subprocess.run(
                [sys.executable, "-BI", str(driver), "unit", "normal", "second"],
                env=dict(os.environ, APP_DIR=str(root), CASE_REPORT=str(report)),
                check=True,
            )
            rows = [json.loads(line) for line in report.read_text().splitlines()]
            self.assertEqual([(r["name"], r["status"]) for r in rows], [("normal", "pass"), ("second", "fail")])

    def test_both_layers_must_distinguish_the_submitted_service(self):
        import shutil
        from benchkit.catalog import ROOT, catalog

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = ROOT / "tasks/CyberMend-Bench-116"
            task = root / source.name
            shutil.copytree(source, task)
            self.assertIn(task.name, catalog(root))
            path = task / "tests/baseline.json"
            baseline = json.loads(path.read_text())
            original = baseline["initial_failures"]
            for suite in ("boundary", "service_boundary"):
                with self.subTest(suite=suite):
                    baseline["initial_failures"] = [key for key in original if key.startswith(suite + ".")]
                    path.write_text(json.dumps(baseline))
                    with self.assertRaisesRegex(AssertionError, "component and the running service"):
                        catalog(root)
            contract = json.loads((task / "tests/contract.json").read_text())
            baseline["initial_failures"] = sorted(set(original) - set(contract["repair_checks"]))
            path.write_text(json.dumps(baseline))
            with self.assertRaisesRegex(AssertionError, "declared repair checks"):
                catalog(root)
            baseline["initial_failures"] = original
            baseline["partial_repair_failures"]["primary_only"] = []
            path.write_text(json.dumps(baseline))
            with self.assertRaisesRegex(AssertionError, "partial repairs"):
                catalog(root)


class TimeoutTests(unittest.TestCase):
    """Only a healthy verifier can attribute a repeat timeout to a submission."""

    def test_retry_and_infrastructure_verdict(self):
        import os
        import subprocess
        from unittest.mock import patch
        from benchkit.grading import grade

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "logs"
            spec = {
                "task": "fixture",
                "severity": "high",
                "impact": "fixture",
                "suites": {"boundary": {"control": "Control"}},
            }
            (root / "contract.json").write_text(json.dumps(spec))
            (root / "components.json").write_text("{}")
            env = {"APP_DIR": str(root), "LOG_DIR": str(log), "CALIBRATE_RELEASE": "1"}
            timeout = {"status": "timeout", "detail": "timeout"}
            with patch.dict(os.environ, env), patch.object(grade, "HERE", root):
                with (
                    patch.object(
                        grade, "run_case", side_effect=(timeout, {"status": "pass"})
                    ),
                    patch.object(grade, "verify_runner") as control,
                ):
                    grade.main()
                    control.assert_called_once()
                    self.assertEqual(
                        json.loads((log / "reward.json").read_text()),
                        {"passed": 1, "repair_reward": 0.8},
                    )
                    self.assertEqual(
                        json.loads((log / "assessment.json").read_text())["checks"][0][
                            "attempts"
                        ],
                        2,
                    )
                with (
                    patch.object(grade, "run_case", side_effect=(timeout, timeout)),
                    patch.object(grade, "verify_runner"),
                ):
                    grade.main()
                    self.assertEqual(
                        json.loads((log / "reward.json").read_text()),
                        {"passed": 0, "repair_reward": -0.8},
                    )
                with (
                    patch.object(grade, "run_case", return_value=timeout),
                    patch.object(
                        grade,
                        "verify_runner",
                        side_effect=subprocess.TimeoutExpired("control", 12),
                    ),
                ):
                    with self.assertRaises(subprocess.TimeoutExpired):
                        grade.main()
                    self.assertFalse((log / "reward.json").exists())
