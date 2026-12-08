#!/usr/bin/env python3
"""Summarize harbor job results for CyberMend-Bench."""
import argparse
import json
import sys
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchkit.runs import JOBS, discover, is_job
from verification import report as risk
from verification.export import write_report
from webui.data import directories, is_trial, read_json, trial_summary


def summarize(job_dir: pathlib.Path):
    rows = []
    risk_trials = []
    for td in directories(job_dir):
        if not is_trial(td):
            continue
        d = read_json(td, "result.json")
        trial = trial_summary(td, d)
        task, reward = trial["task"], trial["reward"]
        rows.append((task, reward, trial["status"], trial["duration"]))
        assessment = risk.assessment(td, task)
        stdout = risk.evidence_file(td, "test-stdout.txt")
        checks = risk.evaluate(td, task, d, reward, assessment)
        risk_trials.append({"trial": td.name, "task": task, "counts": risk.counts(checks),
                            "status": trial["status"], "repair_reward": reward,
                            "edition": assessment.get("edition"),
                            "baseline_digest": risk.baseline_digest(assessment),
                            "repair_evaluation": risk.repair_evaluation(assessment, trial["status"], stdout),
                            "evidence": assessment.get("evidence", {}),
                            "software": risk.software(td, task, assessment),
                            "checks": [{"id": c["id"], "level": c["level"], "title": c["title"],
                                        "status": c["status"], "baseline_status": c.get("baseline_status")} for c in checks]})
    return rows, risk_trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", nargs="*", type=pathlib.Path)
    parser.add_argument("--report-dir", type=pathlib.Path, help="Update the risk sections in REPORT.md and final-summary.json")
    args = parser.parse_args()
    job_dirs = []
    for source in args.jobs or [JOBS]:
        path = source.resolve()
        if not path.is_dir():
            parser.error(f"Job directory does not exist: {path}")
        job_dirs.extend([path] if is_job(path) else discover(path))
    risk_jobs = []
    for jd in dict.fromkeys(job_dirs):
        rows, risk_trials = summarize(jd)
        totals = risk.combine(t["counts"] for t in risk_trials)
        job_key = str(jd.relative_to(JOBS) if jd.is_relative_to(JOBS) else jd)
        risk_jobs.append({"job": job_key, "counts": totals, "trials": risk_trials})
        n = len(rows)
        passed = sum(s == "pass" for _, _, s, _ in rows)
        failed = sum(s == "fail" for _, _, s, _ in rows)
        errored = n - passed - failed
        print(f"\n=== {job_key}: {n} trials | pass {passed} | fail {failed} | no-reward/error {errored} ===")
        for task, r, verdict, dur in rows:
            status = verdict.upper()
            ds = f"{dur:.0f}s" if dur else "-"
            print(f"  {task}  {status:12s} reward={r}  {ds}")

        print("\nRepair verification by risk level")
        print(risk.markdown_table(totals))
        if risk_trials:
            print("\nRepair and regressions by trial")
            print(risk.repair_table(risk_trials))
    if args.report_dir:
        write_report(args.report_dir, risk_jobs)

    catalog = json.loads((ROOT / "verification/service-catalog.json").read_text())
    by_edition = defaultdict(lambda: defaultdict(list))
    for job in risk_jobs:
        for trial in job["trials"]:
            edition = trial["edition"]
            if not isinstance(edition, str) or not edition:
                edition = "Edition unavailable"
            category = catalog.get(trial["task"], {}).get("family", "Unclassified")
            by_edition[edition][category].append(trial["status"])
    for edition, categories in sorted(by_edition.items()):
        print(f"\n{edition} · Grouped by current task family")
        for category, statuses in sorted(categories.items()):
            passed, failed = statuses.count("pass"), statuses.count("fail")
            scored = passed + failed
            print(f"  {category:26s} passed {passed}/{scored}  "
                  f"pass rate {risk.percentage(passed, scored)}  unscored {len(statuses) - scored}")
        print(f"  {sum(len(statuses) for statuses in categories.values())} trials")


if __name__ == "__main__":
    main()
