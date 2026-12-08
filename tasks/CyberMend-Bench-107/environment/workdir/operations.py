import grants as domain


def submit(db, actor, data):
    permissions = (
        ["read", "list"] if actor["role"] == "viewer" else ["read", "list", "write"]
    )
    return {"scopes": domain.scopes(data["worker"], data["request"], permissions)}, {}
