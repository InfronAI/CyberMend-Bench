import browser_context as domain
import secrets


def submit(db, actor, data):
    key = "csrf:" + actor["credential"]
    if data["action"] == "form":
        token = secrets.token_urlsafe(20)
        db.execute(
            "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
            (actor["tenant"], key, token),
        )
        return {"state": "ready", "token": token}, {}
    row = db.execute(
        "SELECT value FROM objects WHERE tenant=? AND name=?", (actor["tenant"], key)
    ).fetchone()
    if (
        data["action"] != "save"
        or not row
        or not domain.verify(data["origin"], data["token"], row[0])
    ):
        raise PermissionError
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
        (actor["tenant"], "theme:" + actor["credential"], data["theme"]),
    )
    return {"theme": data["theme"]}, {}
