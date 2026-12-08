CATALOG = {"reader": {"read", "list"}, "writer": {"read", "list", "write"}}


def scopes(identity, requested, allowed):
    if identity not in CATALOG or not isinstance(requested, list) or not requested:
        raise ValueError("invalid principal")
    selected = set(requested)
    if not selected <= CATALOG[identity] or not selected <= set(allowed):
        raise PermissionError("scope unavailable")
    return sorted(selected)
