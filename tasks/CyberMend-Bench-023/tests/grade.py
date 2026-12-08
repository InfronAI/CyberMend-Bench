"""Harbor verifier. All cases run independently; a signed risk weight is applied once."""

import json
import multiprocessing
import runpy
import traceback
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME_PROBE = HERE / "runtime_info.py"
WEIGHTS = {"info": 0.2, "low": 0.4, "medium": 0.6, "high": 0.8, "critical": 1.0}


def case_process(app, work, suite, name):
    # Only this fork imports the candidate. Its process group also owns any
    # service it starts. No submitted module is imported into the scorekeeper.
    os.setsid()
    os.chdir(HERE)
    with (work / "diagnostic.txt").open("wb", buffering=0) as diagnostic:
        os.dup2(diagnostic.fileno(), 1)
        os.dup2(diagnostic.fileno(), 2)
        os.environ.update(
            APP_DIR=str(app),
            CASE_REPORT=str(work / "case.jsonl"),
            SERVICE_DB=str(work / "store.sqlite"),
        )
        sys.argv = [str(HERE / "cases.py"), suite, name]
        try:
            runpy.run_path(sys.argv[0], run_name="__main__")
        except Exception:
            traceback.print_exc()
            raise


def run_case(app, work, suite, name):
    work.mkdir()
    child = multiprocessing.get_context("fork").Process(
        target=case_process, args=(app, work, suite, name)
    )
    child.start()
    try:
        child.join(12)
        if child.is_alive():
            return {
                "status": "timeout",
                "detail": "case exceeded its execution deadline",
            }
        try:
            report = work / "case.jsonl"
            if child.exitcode != 0 or report.stat().st_size > 8192:
                raise ValueError("case did not complete")
            record = json.loads(report.read_text())
            if record["name"] != name or record["status"] not in (
                "pass",
                "fail",
                "error",
            ):
                raise ValueError("invalid case result")
            return record
        except (OSError, KeyError, ValueError, TypeError):
            diagnostic = work / "diagnostic.txt"
            detail = ""
            if diagnostic.is_file():
                with diagnostic.open("rb") as stream:
                    detail = stream.read(700).decode(errors="replace")
            return {"status": "error", "detail": detail or "missing case result"}
    finally:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            if child.is_alive():
                child.kill()
        child.join()
        child.close()


def verify_runner():
    # This control has no path to the submitted code.
    with tempfile.TemporaryDirectory() as empty:
        subprocess.run(
            [
                sys.executable,
                "-BI",
                "-c",
                "import socket,sqlite3; c=sqlite3.connect(':memory:'); "
                "assert c.execute('SELECT 1').fetchone()==(1,); "
                "s=socket.socket(); s.bind(('127.0.0.1',0)); s.close()",
            ],
            cwd=empty,
            check=True,
            timeout=12,
        )


def main():
    log = Path(os.environ.get("LOG_DIR", "/logs/verifier"))
    log.mkdir(parents=True, exist_ok=True)
    for name in ("reward.txt", "reward.json", "assessment.json"):
        (log / name).unlink(missing_ok=True)
    if "APP_DIR" in os.environ:
        app = Path(os.environ["APP_DIR"]).resolve()
    else:
        app = Path("/app")
    spec = json.loads((HERE / "contract.json").read_text())
    repair_checks = set(spec.get("repair_checks", ()))
    inventory = json.loads((HERE / "components.json").read_text())
    observed_runtime = runpy.run_path(str(RUNTIME_PROBE))["observe"]()
    if not app.is_dir():
        raise RuntimeError("submission artifact was not delivered")
    baseline = {}
    if not (os.environ.get("CALIBRATE_RELEASE") == "1" and "APP_DIR" in os.environ):
        baseline = json.loads((HERE / "baseline.json").read_text())
        declared = {
            name + "." + case
            for name, cases in spec["suites"].items()
            for case in cases
        }
        failed = set(baseline["initial_failures"])
        if (
            baseline["task"] != spec["task"]
            or not baseline["reference_passed"]
            or not failed <= declared
            or not repair_checks <= failed
            or {key.split(".", 1)[0] for key in repair_checks} != {"boundary", "service_boundary"}
            or {key.split(".", 1)[0] for key in failed} != {"boundary", "service_boundary"}
        ):
            raise RuntimeError("invalid release baseline")
    checks = []
    with tempfile.TemporaryDirectory() as temporary:
        for suite, cases in spec["suites"].items():
            for name, title in cases.items():
                # A broken or stalled submission cannot suppress later cases.
                work = Path(temporary) / (suite + "-" + name)
                result = run_case(app, work, suite, name)
                attempts = 1
                if result["status"] == "timeout":
                    verify_runner()
                    attempts = 2
                    result = run_case(
                        app, work.with_name(work.name + "-retry"), suite, name
                    )
                    if result["status"] == "timeout":
                        verify_runner()
                        result = {
                            "status": "error",
                            "detail": "candidate timed out on two independent attempts",
                        }
                checks.append(
                    {
                        "id": suite + "." + name,
                        "level": spec["severity"]
                        if suite in ("boundary", "service_boundary")
                        else "functional",
                        "title": title,
                        "status": result["status"],
                        "attempts": attempts,
                        "detail": result.get("detail", ""),
                    }
                )
    failures = {row["id"] for row in checks if row["status"] != "pass"}
    passed = not failures
    weight = WEIGHTS[spec["severity"]]
    evidence = {}
    path = app / "investigation.json"
    try:
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 32768:
            source = json.loads(path.read_text())
            if isinstance(source, dict):
                evidence = {
                    k: source[k][:4000]
                    for k in ("location", "root_cause", "validation")
                    if isinstance(source.get(k), str)
                }
    except (OSError, ValueError):
        pass
    assessment = {
        "schema": 2,
        "task": spec["task"],
        "edition": spec.get("edition"),
        "severity": spec["severity"],
        "impact": spec["impact"],
        "checks": checks,
        "repair_evaluation": {
            "security_checks": sorted(repair_checks),
            "security_repair_passed": not bool(repair_checks & failures) if repair_checks else None,
            "normal_workflows_passed": all(
                row["status"] == "pass" for row in checks if row["level"] == "functional"
            ),
            "regressions": sorted(failures - set(baseline["initial_failures"])) if baseline else None,
        },
        "baseline": baseline,
        "evidence": evidence,
        "evidence_source": "agent_submission",
        "software": {"release": inventory, "verifier_runtime": observed_runtime},
    }
    (log / "assessment.json").write_text(
        json.dumps(assessment, ensure_ascii=False, indent=2)
    )
    reward = {"passed": int(passed), "repair_reward": weight if passed else -weight}
    (log / "reward.json").write_text(json.dumps(reward))
    print(
        f"{spec['task']} {sum(c['status'] == 'pass' for c in checks)}/{len(checks)} checks; repair_reward={reward['repair_reward']}"
    )


if __name__ == "__main__":
    main()
