"""Job-level trial pass rates from the verifier evidence for each individual run."""
from verification.report import baseline_digest

SEVERITIES = ("info", "low", "medium", "high", "critical")
SCOPES = ("overall", "security", "business")


def empty_rates():
    return {
        "thresholds": {
            threshold: {scope: dict.fromkeys(("pass", "fail", "unknown", "absent"), 0) for scope in SCOPES}
            for threshold in ("all", *SEVERITIES)
        },
        "regressions": {"affected": 0, "decided": 0},
    }


def verdict(checks, threshold):
    if checks is None:
        return "unknown"
    accepted = SEVERITIES[SEVERITIES.index(threshold):] if threshold != "all" else None
    states = []
    ambiguous = False
    for check in checks:
        level = check.get("impact_level", check["level"])
        if accepted is None or level in accepted or (threshold == "info" and level == "functional"):
            states.append(check["status"])
        elif level == "functional" and check["status"] != "pass":
            ambiguous = True
    if any(s in ("fail", "error") for s in states):
        return "fail"
    if ambiguous or any(s != "pass" for s in states):
        return "unknown"
    return "pass" if states else "absent"


def record_trial(rates, status, checks, snapshot, evaluation):
    if status not in ("pass", "fail"):
        return
    business = [c for c in checks if c["level"] == "functional"] if checks else None
    security = None
    if evaluation:
        ids = set(evaluation["security_checks"])
        security = [c for c in checks if c["id"] in ids]
        if {c["id"] for c in security} != ids:
            security = None
    elif "repair_evaluation" in snapshot:
        # The snapshot declared split outcomes but failed the consistency checks.
        business = None

    strict = {}
    for threshold, metrics in rates["thresholds"].items():
        overall = status if threshold == "all" else verdict(checks or None, threshold)
        if not checks and status == "pass":
            overall = "pass"
        for scope, result in (("overall", overall), ("security", verdict(security, threshold)),
                              ("business", verdict(business, threshold))):
            metrics[scope][result] += 1
            if threshold == "all":
                strict[scope] = result

    if business and baseline_digest(snapshot) and snapshot["baseline"].get("reference_passed") is True:
        affected = any(c.get("baseline_status") == "pass" and c["status"] in ("fail", "error") for c in business)
        known = all(c.get("baseline_status") in ("pass", "fail") and c["status"] in ("pass", "fail", "error")
                    for c in business)
        if affected or known:
            rates["regressions"]["decided"] += 1
            rates["regressions"]["affected"] += int(affected)
    return strict
