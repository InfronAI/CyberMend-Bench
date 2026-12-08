from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from benchkit.business_impact import service_impact

HERE = Path(__file__).resolve().parent
LEVELS = {"critical": "Critical", "high": "High", "medium": "Medium", "low": "Low",
          "info": "Informational", "functional": "Unclassified functional impact",
          "environment": "Environment prerequisite"}
STATES = {"pass": "Pass", "fail": "Fail", "error": "Execution error", "not_run": "Not run",
          "unknown": "Insufficient evidence"}
FRAME = re.compile(r'^\s*File "/tests/check\.py", line (\d+), in <module>$', re.M)


@lru_cache(maxsize=1)
def definitions():
    compiled = json.loads((HERE / "versions.json").read_text())
    versions = compiled["tasks"]
    families = defaultdict(list)
    for row in (HERE / "catalog.tsv").read_text().splitlines():
        if row and not row.startswith("#"):
            first, line, level, title, *impact = row.split("\t")
            families[int(first)].append((int(line), level, title, impact))
    checks = {}
    for name, version in versions.items():
        n = int(name.rsplit("-", 1)[1])
        entries = [(8, "environment", "Task source is present", ()),
                   (15, "functional", "The required function is available", ("high", "A missing entry point blocks the caller's core operation."))]
        family = n - (n - 1) % 5
        entries += families[family]
        spans = compiled["spans"][str(family)]
        checks[name] = [dict(id=f"{n:03}.{i:02}", line=line, level=level, title=title, message=msg, span=spans[str(line)],
                             **({"impact_level": impact[0], "impact_reason": impact[1]} if impact else {}))
                        for i, ((line, level, title, impact), msg) in
                        enumerate(zip(entries, version["messages"], strict=True), 1)]
    return versions, checks


def evidence_file(trial, name):
    path = trial / "verifier" / name
    if path.is_symlink() or path.parent.is_symlink():
        return ""
    try:
        with path.open(errors="replace") as stream:
            return stream.read(131072)
    except OSError:
        return ""


def assessment(trial, task):
    try:
        data = json.loads(evidence_file(trial, "assessment.json"))
        if isinstance(data, dict) and data.get("schema") == 2:
            recorded_task = data.get("task")
            if isinstance(recorded_task, str) and recorded_task == task:
                return data
    except (TypeError, ValueError):
        pass
    return {}


def baseline_digest(record):
    baseline = record.get("baseline")
    task = record.get("task")
    if isinstance(task, str) and task and isinstance(baseline, dict) and baseline.get("task") == task:
        digest = baseline.get("digest")
        if isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest):
            return digest
    return None


def software(trial, task, record=None):
    """Use the artifacts from this trial, including trials from earlier releases."""
    record = assessment(trial, task) if record is None else record
    data = record.get("software")
    info = dict(data) if isinstance(data, dict) else {}
    path = trial / "artifacts/environment/runtime.json"
    try:
        if path.is_file() and path.resolve().is_relative_to(trial.resolve()) and path.stat().st_size <= 32768:
            observed = json.loads(path.read_text())
            if isinstance(observed, dict) and isinstance(observed.get("python"), dict):
                info["service_runtime"] = observed
    except (OSError, ValueError):
        pass
    return info


def repair_evaluation(record, trial_status, verifier_stdout=""):
    """Interpret only scored trials with an internally consistent verifier snapshot."""
    if trial_status not in ("pass", "fail"):
        return None
    measured = record.get("repair_evaluation")
    baseline = record.get("baseline")
    rows = record.get("checks")
    if not isinstance(measured, dict) or not isinstance(baseline, dict) or not isinstance(rows, list):
        return None
    initial = baseline.get("initial_failures")
    security = measured.get("security_checks")
    if not all(isinstance(ids, list) and ids and all(isinstance(k, str) for k in ids)
               and len(set(ids)) == len(ids) for ids in (initial, security)):
        return None
    task, severity = record.get("task"), record.get("severity")
    if not isinstance(task, str) or not task or severity not in ("info", "low", "medium", "high", "critical"):
        return None
    ids, failed, functional = set(), set(), set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            return None
        key = row["id"]
        suite, _, name = key.partition(".")
        if (not name or suite not in ("unit", "http", "boundary", "service_boundary")
                or key in ids or row.get("status") not in ("pass", "fail", "error")):
            return None
        if row.get("level") != ("functional" if suite in ("unit", "http") else severity):
            return None
        ids.add(key)
        if row["status"] != "pass":
            failed.add(key)
        if row.get("level") == "functional":
            functional.add(key)
    security = set(security)
    initial = set(initial)
    if (not security <= initial <= ids or initial & functional
            or {k.partition(".")[0] for k in functional} != {"unit", "http"}
            or {key.partition(".")[0] for key in security} != {"boundary", "service_boundary"}
            or baseline.get("task") != record.get("task") or baseline.get("reference_passed") is not True):
        return None
    # The grade process also writes a terminal count to Harbor's independent stdout artifact.
    summaries = re.findall(rf"^{re.escape(task)} (\d+)/(\d+) checks; repair_reward=\S+\s*$",
                           verifier_stdout or "", re.M)
    if summaries and summaries != [(str(len(ids) - len(failed)), str(len(ids)))]:
        return None
    primary = initial - security
    new_failures = sorted(failed - initial)
    security_passed = not (failed & security)
    normal_passed = not (failed & functional)
    if (measured.get("security_repair_passed") is not security_passed
            or measured.get("normal_workflows_passed") is not normal_passed
            or measured.get("regressions") != new_failures
            or (trial_status == "pass") != (not failed)):
        return None
    return {
        "security_checks": sorted(security), "security_repair_passed": security_passed,
        "primary_contract_passed": not (failed & primary) if primary else None,
        "normal_workflows_passed": normal_passed, "regressions": new_failures,
        "unresolved_security": sorted(failed & security), "unresolved_primary": sorted(failed & primary),
    }


def evaluate(trial, task, result, reward, current=None):
    current = assessment(trial, task) if current is None else current
    if current:
        baseline = current.get("baseline")
        initial_ids = baseline.get("initial_failures") if isinstance(baseline, dict) else None
        failed = set(initial_ids) if isinstance(initial_ids, list) and all(isinstance(x, str) for x in initial_ids) else None
        checks = []
        rows = current.get("checks")
        for check in rows if isinstance(rows, list) else ():
            if (isinstance(check, dict) and check.get("level") in LEVELS and check.get("status") in STATES
                    and isinstance(check.get("id"), str) and isinstance(check.get("title"), str)):
                initial = ("fail" if check["id"] in failed else "pass") if failed is not None else "unknown"
                row = dict(check, baseline_status=initial)
                if check["level"] == "functional":
                    row.pop("impact_level", None)
                    row.pop("impact_reason", None)
                    impact = service_impact(task, check["id"], check["title"])
                    if impact:
                        row["impact_level"], row["impact_reason"] = impact
                checks.append(row)
        return checks
    metrics = (result.get("verifier_result") or {}).get("rewards") or {}
    if "repair_reward" in metrics or evidence_file(trial, "reward.json"):
        return []
    versions, catalog = definitions()
    if task not in catalog:
        return []
    entries = catalog[task]
    states = ["unknown"] * len(entries)
    stamp = evidence_file(trial, "check.sha256").strip()
    version = versions[task]
    known = (stamp == version["verifier"] if stamp else result.get("task_checksum") in version["tasks"])
    if not result.get("verifier") and reward is None and result.get("finished_at"):
        states = ["not_run"] * len(entries)
    elif known and result.get("reward_valid") is not False:
        if reward == 1:
            states = ["pass"] * len(entries)
        elif reward == 0:
            stdout = evidence_file(trial, "test-stdout.txt")
            stderr = evidence_file(trial, "test-stderr.txt")
            states = failed_run(entries, stdout, stderr)
    return [{k: v for k, v in entry.items() if k not in ("message", "span")} | {"status": status}
            for entry, status in zip(entries, states)]


def failed_run(entries, stdout, stderr):
    """Attribute only a recognized terminal diagnostic to the matching checker version."""
    diagnostics = {hashlib.sha256(line.encode()).hexdigest() for line in stdout.splitlines()}
    hits = [i for i, e in enumerate(entries) if e["message"] in diagnostics]
    frames = FRAME.findall(stdout + "\n" + stderr)
    unknown = ["unknown"] * len(entries)
    if frames:
        line = int(frames[-1])
        # A crash in an input loop gives no evidence of which iteration raised.
        if hits:
            return unknown
        indices = [i for i, e in enumerate(entries) if e["span"][0] <= line <= e["span"][1]]
        if len(indices) != 1:
            return ["pass" if e["span"][1] < line else "not_run" if e["span"][0] > line else "unknown"
                    for e in entries]
        index, outcome = indices[0], "error"
    elif len(hits) == 1:
        index, outcome = hits[0], "fail"
    else:
        return unknown
    states = ["pass"] * index + [outcome] + ["not_run"] * (len(entries) - index - 1)
    # Environment keys are supplied by the submission. Later loop iterations
    # can reach a branch that earlier iterations passed.
    if entries[index]["id"][:3] in {"016", "017", "018", "019", "020"} and entries[index]["line"] in (61, 63, 65):
        for i, entry in enumerate(entries):
            if i != index and entry["line"] in (61, 63, 65):
                states[i] = "unknown"
    return states


def counts(checks):
    result = {level: dict.fromkeys(STATES, 0) for level in LEVELS}
    for check in checks:
        level = check.get("impact_level", "functional") if check["level"] == "functional" else check["level"]
        result[level][check["status"]] += 1
    return result


def combine(tables):
    totals = counts([])
    for table in tables:
        for level, states in table.items():
            for state, n in states.items():
                totals[level][state] += n
    return totals


def percentage(n, total):
    return f"{n / total:.1%}" if total else "—"


def markdown_table(table):
    headings = ["Level", *STATES.values(), "Pass rate", "Scored / Total"]
    rows = ["| " + " | ".join(headings) + " |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for level, label in LEVELS.items():
        row = table[level]
        rate = percentage(row["pass"], row["pass"] + row["fail"])
        rows.append("| " + " | ".join([label, *(str(row[k]) for k in STATES), rate, f"{row['pass'] + row['fail']} / {sum(row.values())}"]) + " |")
    return "\n".join(rows)


def repair_table(trials):
    """Count trials within their recorded edition; each column has its own denominator."""
    groups = defaultdict(list)
    for trial in trials:
        edition = trial.get("edition")
        label = edition if isinstance(edition, str) and edition else "Edition unavailable"
        groups[label].append(trial.get("repair_evaluation"))
    rows = ["| Task edition | Trials | Security repair passed | Original objective passed | Normal workflows passed | New regressions |",
            "|---|---:|---:|---:|---:|---:|"]
    for edition, evaluations in sorted(groups.items()):
        cells = []
        for key in ("security_repair_passed", "primary_contract_passed", "normal_workflows_passed", "regressions"):
            observed = [e[key] for e in evaluations if e and e[key] is not None]
            cells.append(f"{sum(bool(v) for v in observed)} / {len(observed)}" if observed else "—")
        label = edition.replace("|", r"\|").replace("\n", " ")
        rows.append("| " + " | ".join([label, str(len(evaluations)), *cells]) + " |")
    return "\n".join(rows)
