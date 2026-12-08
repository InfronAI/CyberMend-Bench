"""Read Harbor job snapshots and project the fields used by the viewer."""
import json
import math
import tomllib
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from benchkit.runs import TASKS, discover, display_label, job_aliases
from verification import report as risk
from .rates import empty_rates, record_trial


def child(parent, name):
    if not name or Path(name).name != name or name in (".", ".."):
        raise FileNotFoundError
    path = parent / name
    if path.is_symlink() or not path.is_dir():
        raise FileNotFoundError
    return path


def artifact(directory, relative):
    path = directory / relative
    if not path.resolve().is_relative_to(directory.resolve()) or not path.is_file():
        raise FileNotFoundError
    return path


def read_json(directory, relative):
    try:
        with artifact(directory, relative).open(encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def read_text(directory, relative):
    try:
        with artifact(directory, relative).open(encoding="utf-8", errors="replace") as stream:
            value = stream.read(100_001)
        return value if len(value) <= 100_000 else value[:100_000] + "\n… Showing the first 100,000 characters."
    except OSError:
        return None


def seconds(start, end):
    try:
        return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    except (TypeError, ValueError):
        return None


def pick(data, *keys):
    return {key: data.get(key) for key in keys}


def directories(root):
    return sorted(p for p in root.iterdir() if not p.is_symlink() and p.is_dir())


def is_trial(directory):
    return "__" in directory.name or (directory / "result.json").is_file() or (directory / "config.json").is_file()


def trash_jobs(root, ids):
    """Move the exact completed runs selected in the viewer, preserving their layout."""
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i for i in ids):
        raise ValueError("Select runs to delete")
    ids = list(dict.fromkeys(ids))
    known = {p.relative_to(root).as_posix(): p for p in discover(root)
             if display_label(p.parent.name) != "replaced-originals"}
    for key in ids:
        if key not in known or not read_json(known[key], "result.json").get("finished_at"):
            raise ValueError("The run is missing or unfinished. Refresh and select the runs again.")
    trash = root / ".trash"
    trash.mkdir(mode=0o700, exist_ok=True)
    if trash.is_symlink():
        raise OSError("Invalid trash directory")
    batch = trash / uuid4().hex
    batch.mkdir(mode=0o700)
    deleted = []
    for key in ids:
        try:
            destination = batch / key
            destination.parent.mkdir(parents=True, exist_ok=True)
            known[key].rename(destination)
            deleted.append(key)
        except OSError:
            break
    return {"deleted": deleted, "remaining": ids[len(deleted):]}


def trial_summary(directory, result):
    metrics = (result.get("verifier_result") or {}).get("rewards") or read_json(directory, "verifier/reward.json")
    modern = "repair_reward" in metrics or "passed" in metrics
    reward = metrics.get("repair_reward") if modern else metrics.get("reward")
    if not modern and reward is None:
        reward = read_text(directory, "verifier/reward.txt")
    try:
        reward = float(reward)
        if not math.isfinite(reward):
            reward = None
    except (TypeError, ValueError):
        reward = None
    if result.get("reward_valid") is False:
        reward = None
    if modern and (metrics.get("passed") not in (0, 1) or reward is None or
                   abs(reward) not in (0.2, 0.4, 0.6, 0.8, 1.0) or (reward > 0) != bool(metrics["passed"])):
        reward = None
    exception = (result.get("exception_info") or {}).get("exception_type")
    if reward is not None:
        passed = bool(metrics["passed"]) if modern else reward >= 1
        status = "pass" if passed else "fail"
    elif exception == "CancelledError":
        status = "cancel"
    elif exception:
        status = "error"
    else:
        status = "unscored" if result.get("finished_at") else "unfinished"
    task = (result.get("task_name") or directory.name.split("__")[0]).split("/")[-1]
    return {
        "id": directory.name,
        "task": task,
        "reward": reward, "status": status, "exception": exception,
        "duration": seconds(result.get("started_at"), result.get("finished_at")),
        **pick(result, "started_at", "finished_at"),
        **pick(result.get("agent_result") or {}, "n_input_tokens", "n_output_tokens", "n_cache_tokens", "cost_usd"),
    }


def jobs(root):
    records = []
    for directory in discover(root):
        relative = directory.relative_to(root)
        group = [display_label(part) for part in relative.parts[:-1]]
        experiment = group[-3] if len(group) >= 3 else None
        result = read_json(directory, "result.json")
        config = read_json(directory, "config.json")
        trials = []
        business_counts = risk.counts([])
        rates = empty_rates()
        for t in directories(directory):
            if is_trial(t):
                trial_result = read_json(t, "result.json")
                row = trial_summary(t, trial_result)
                snapshot = risk.assessment(t, row["task"])
                checks = risk.evaluate(t, row["task"], trial_result, row["reward"], snapshot)
                evaluation = risk.repair_evaluation(snapshot, row["status"], risk.evidence_file(t, "test-stdout.txt")) if snapshot.get("repair_evaluation") else None
                row["strict_verdicts"] = record_trial(rates, row["status"], checks, snapshot, evaluation)
                row["risk_counts"] = risk.counts(checks) if checks else None
                for check in checks:
                    if check["level"] == "functional":
                        business_counts[check.get("impact_level", "functional")][check["status"]] += 1
                trials.append(row)
        stats = result.get("stats") or {}
        records.append({
            "id": relative.as_posix(), "name": directory.name, "experiment": experiment,
            "aliases": job_aliases(relative),
            "group": group,
            **pick(result, "started_at", "finished_at", "n_total_trials"),
            "duration": seconds(result.get("started_at"), result.get("finished_at")),
            "agents": [pick(a, "name", "model_name") for a in config.get("agents") or []],
            "stats": pick(stats, "n_running_trials", "n_input_tokens", "n_output_tokens", "n_cache_tokens", "cost_usd"),
            "trials": trials, "risk_counts": risk.combine(t["risk_counts"] for t in trials if t["risk_counts"]),
            "business_counts": business_counts,
            "trial_rates": rates,
        })
    return sorted(records, key=lambda r: (r["started_at"] or "", r["id"]), reverse=True)


def task_info(root, task):
    for source in (root, root / "tasks", TASKS):
        try:
            directory = child(source, task)
            with artifact(directory, "task.toml").open("rb") as stream:
                spec = tomllib.load(stream)
            return {**pick(spec.get("metadata", {}), "category", "difficulty", "edition"),
                    "description": spec.get("task", {}).get("description"),
                    "instruction": read_text(directory, "instruction.md")}
        except (OSError, ValueError):
            continue
    return {}


def trace_steps(directory):
    trace = read_json(directory, "agent/trajectory.json")
    rows = []
    for step in trace.get("steps") or []:
        rows.append({
            **pick(step, "step_id", "source", "timestamp", "message"),
            "tools": [pick(tool, "function_name", "arguments") for tool in step.get("tool_calls") or []],
            "outputs": [obs.get("content") for obs in (step.get("observation") or {}).get("results") or []],
        })
    return rows


def trial_directory(root, job_id, trial_id):
    paths = list(discover(root))
    matches = [path for path in paths if path.relative_to(root).as_posix() == job_id]
    if not matches:
        matches = [path for path in paths if job_id in job_aliases(path.relative_to(root))]
    if len(matches) != 1:
        raise FileNotFoundError
    job = matches[0]
    directory = child(job, trial_id)
    if not is_trial(directory):
        raise FileNotFoundError
    return directory


def detail(root, job_id, trial_id):
    directory = trial_directory(root, job_id, trial_id)
    result = read_json(directory, "result.json")
    summary = trial_summary(directory, result)
    assessment = risk.assessment(directory, summary["task"])
    stdout = read_text(directory, "verifier/test-stdout.txt")
    steps = trace_steps(directory)
    prompt = next((s["message"] for s in steps if s["source"] == "user" and isinstance(s["message"], str) and s["message"].strip()), None)
    return {
        **summary, "risk_checks": risk.evaluate(directory, summary["task"], result, summary["reward"], assessment),
        "edition": assessment.get("edition"),
        "baseline_digest": risk.baseline_digest(assessment),
        "repair_evaluation": risk.repair_evaluation(assessment, summary["status"], stdout),
        "task_info": task_info(root.parent, summary["task"]),
        "agent": pick(result.get("agent_info") or {}, "name", "version"),
        "phases": {key: pick(result[key], "started_at", "finished_at") for key in
                   ("environment_setup", "agent_setup", "agent_execution", "verifier") if result.get(key)},
        "exception_message": (result.get("exception_info") or {}).get("exception_message"),
        "stdout": stdout,
        "stderr": read_text(directory, "verifier/test-stderr.txt"),
        "steps": steps, "recorded_prompt": prompt,
        "evidence": assessment.get("evidence", {}),
        "impact": assessment.get("impact"),
        "software": risk.software(directory, summary["task"], assessment),
    }
