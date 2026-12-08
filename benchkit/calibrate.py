"""Calibrate the initial service, the reference repair and each independent partial repair."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

if __package__:
    from .catalog import WEIGHTS, release_digest
    from .components import save
else:
    from catalog import WEIGHTS, release_digest
    from components import save

ROOT = Path(__file__).resolve().parents[1]


def phase_failures(contract, assessment, metrics):
    if (assessment.get("schema") != 2 or any(assessment.get(key) != contract[key]
            for key in ("task", "edition", "severity"))):
        raise ValueError("assessment identity differs from the release contract")
    expected = {
        f"{suite}.{case}": "functional" if suite in ("unit", "http") else contract["severity"]
        for suite, cases in contract["suites"].items() for case in cases
    }
    seen = set()
    failures = {}
    for row in assessment["checks"]:
        key = row["id"]
        if key in seen or key not in expected or row["level"] != expected[key]:
            raise ValueError(f"duplicate, undeclared or misclassified check: {key}")
        seen.add(key)
        if row["status"] not in ("pass", "fail"):
            raise ValueError(f"{key}: {row['status']}: {row.get('detail', '')}")
        if row["status"] == "fail":
            failures[key] = row["detail"]
    if missing := expected.keys() - seen:
        raise ValueError(f"checks missing from assessment: {', '.join(sorted(missing))}")
    weight = WEIGHTS[contract["severity"]]
    if (metrics.get("passed") != int(not failures)
            or type(metrics.get("repair_reward")) not in (int, float)
            or metrics["repair_reward"] != (-weight if failures else weight)):
        raise ValueError(f"reward differs from measured results at weight {weight}")
    evaluation = assessment.get("repair_evaluation", {})
    repair = set(contract["repair_checks"])
    normal_passed = all(expected[key] != "functional" for key in failures)
    if (evaluation.get("security_checks") != sorted(repair)
            or evaluation.get("security_repair_passed") is not repair.isdisjoint(failures)
            or evaluation.get("normal_workflows_passed") is not normal_passed
            or evaluation.get("regressions", []) is not None):
        raise ValueError("repair evaluation differs from this phase's checks")
    return failures


def calibrate(task):
    digest = release_digest(task)
    contract = json.loads((task / "tests/contract.json").read_text())
    with tempfile.TemporaryDirectory(prefix="vulex-calibrate-") as temporary:
        work = Path(temporary)
        outcomes = {}
        initial = task / "environment/workdir"
        security = task / "solution/security"
        combined = tomllib.loads((task / "task.toml").read_text())["metadata"]["repair"]["scope"] != "family"
        if combined and not any(path.is_file() for path in security.rglob("*")):
            raise ValueError(f"{task.name}: missing independent security repair")
        phases = ["baseline", "reference"]
        if combined:
            phases.extend(("security_only", "primary_only"))
        for phase in phases:
            app = work / phase
            log = work / ("results-" + phase)
            shutil.copytree(initial, app)
            env = dict(
                os.environ, APP_DIR=str(app), LOG_DIR=str(log), CALIBRATE_RELEASE="1"
            )
            if phase in ("reference", "primary_only"):
                subprocess.run(
                    ["sh", str(task / "solution/solve.sh")], env=env, check=True
                )
            if phase == "security_only":
                shutil.copytree(security, app, dirs_exist_ok=True)
            if phase == "primary_only":
                for patch in security.rglob("*"):
                    if patch.is_file():
                        relative = patch.relative_to(security)
                        if (initial / relative).exists():
                            shutil.copy2(initial / relative, app / relative)
                        else:
                            (app / relative).unlink()
            subprocess.run(
                [sys.executable, "-BI", str(task / "tests/grade.py")],
                env=env,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            assessment = json.loads((log / "assessment.json").read_text())
            metrics = json.loads((log / "reward.json").read_text())
            try:
                outcomes[phase] = phase_failures(contract, assessment, metrics)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"{phase}: {exc}") from exc
        failures = list(outcomes["baseline"])
        repair_checks = set(contract["repair_checks"])
        valid = (
            repair_checks <= set(failures)
            and {key.split(".", 1)[0] for key in repair_checks} == {"boundary", "service_boundary"}
            and any(k.startswith("boundary.") for k in failures)
            and any(k.startswith("service_boundary.") for k in failures)
            and all(k.startswith(("boundary.", "service_boundary.")) for k in failures)
            and not outcomes["reference"]
        )
        if combined:
            remaining = set(failures) - repair_checks
            valid = (valid and bool(remaining)
                     and set(outcomes["security_only"]) == remaining
                     and set(outcomes["primary_only"]) == repair_checks)
        if release_digest(task) != digest:
            raise ValueError("task changed during calibration")
        return valid, failures, outcomes, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="*", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--write-baselines",
        action="store_true",
        help="Record reviewed initial failures in the release index",
    )
    args = parser.parse_args()
    tasks = [t.resolve() for t in args.tasks] or sorted(
        (ROOT / "tasks").glob("CyberMend-Bench-[0-9][0-9][0-9]")
    )
    checked = {}
    success = True
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(calibrate, task): task for task in tasks}
        for future in as_completed(pending):
            task = pending[future]
            name = task.name
            try:
                valid, failures, details, digest = future.result()
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
                success = False
                print(name, "ERROR", str(exc), flush=True)
                continue
            baseline = {
                "task": name,
                "digest": digest,
                "initial_failures": sorted(failures),
                "reference_passed": not details["reference"],
            }
            if "security_only" in details:
                baseline["partial_repair_failures"] = {
                    phase: sorted(details[phase]) for phase in ("security_only", "primary_only")
                }
            destination = task / "tests/baseline.json"
            if not args.write_baselines:
                try:
                    valid = valid and json.loads(destination.read_text()) == baseline
                except (OSError, ValueError) as exc:
                    print(name, "invalid published baseline:", str(exc), flush=True)
                    valid = False
            checked[destination] = baseline
            success = success and valid
            print(
                name,
                "OK" if valid else "FAIL",
                ",".join(failures) if valid else json.dumps(details),
                flush=True,
            )
    if success and args.write_baselines:
        for destination, record in checked.items():
            if release_digest(destination.parents[1]) != record["digest"]:
                print(record["task"], "ERROR task changed before publication", flush=True)
                return 1
        for destination, record in checked.items():
            save(destination, record)
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
