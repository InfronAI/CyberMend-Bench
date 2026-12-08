import re

ACTIONS = {"read", "write", "delete"}
RESOURCE_RE = re.compile(r"^/projects/([a-z0-9-]{3,32})/([a-z0-9_.-]{1,64})$")


def can_access(user, action, resource):
    if (
        not isinstance(user, dict)
        or action not in ACTIONS
        or not isinstance(resource, str)
    ):
        return False
    tenant = user.get("tenant_id")
    role = user.get("role")
    scopes = user.get("scopes")
    if not isinstance(tenant, str) or not re.fullmatch(r"[a-z0-9-]{3,32}", tenant):
        return False
    if (
        role not in {"viewer", "editor", "owner"}
        or not isinstance(scopes, list)
        or not all(isinstance(s, str) for s in scopes)
    ):
        return False
    match = RESOURCE_RE.fullmatch(resource)
    if not match or match.group(1) != tenant or ".." in resource or "*" in resource:
        return False
    required = f"projects:{action}"
    if required not in scopes:
        return False
    if action == "delete" and role != "owner":
        return False
    if (action == "write" and role != "owner") or (
        action == "read" and role == "viewer"
    ):
        return False
    return True
