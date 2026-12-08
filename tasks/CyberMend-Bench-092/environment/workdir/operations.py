import entitlements as domain


def submit(db, actor, data):
    if actor["role"] not in {"owner", "editor"}:
        raise PermissionError("worker grant required")
    slug = data["statement"]
    member = {
        "tenant_id": actor["tenant"],
        "role": actor["role"],
        "scopes": ["projects:read"],
    }
    if not domain.can_access(member, "read", f"/projects/{actor['tenant']}/{slug}"):
        raise PermissionError("statement unavailable")
    row = db.execute(
        "SELECT title FROM business_records WHERE tenant=? AND slug=?",
        (actor["tenant"], slug),
    ).fetchone()
    if row is None:
        raise LookupError
    return {"title": row["title"]}, {}
