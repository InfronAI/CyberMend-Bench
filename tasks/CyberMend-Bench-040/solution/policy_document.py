import json

ALLOWED_ACTIONS = {"read", "write", "delete", "admin"}
ALLOWED_EFFECTS = {"allow", "deny"}


def _reject_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _valid_resource(value):
    return (
        isinstance(value, str)
        and value.startswith("/")
        and ".." not in value
        and "*" not in value
        and "//" not in value
        and len(value) <= 80
    )


def load_policy(text):
    try:
        data = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError("policy must be JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("policy must be an object")
    if set(data) != {"version", "default_deny", "rules"}:
        raise ValueError("unexpected policy keys")
    if data["version"] != 1 or data["default_deny"] is not True:
        raise ValueError("invalid policy header")
    rules = data["rules"]
    if not isinstance(rules, list) or not 1 <= len(rules) <= 5:
        raise ValueError("invalid rules")
    normalized = []
    seen = set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {"effect", "action", "resource"}:
            raise ValueError("invalid rule shape")
        effect = rule["effect"]
        action = rule["action"]
        resource = rule["resource"]
        if (
            effect not in ALLOWED_EFFECTS
            or action not in ALLOWED_ACTIONS
            or not _valid_resource(resource)
        ):
            raise ValueError("invalid rule")
        key = (effect, action, resource)
        if key in seen:
            raise ValueError("duplicate rule")
        seen.add(key)
        normalized.append({"effect": effect, "action": action, "resource": resource})
    normalized.sort(key=lambda item: (item["resource"], item["action"], item["effect"]))
    return {"version": 1, "default_deny": True, "rules": normalized}
