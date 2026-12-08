import recovery as domain
import json
from service_time import epoch
from challenge_store import create


def submit(db, actor, data):
    if data["action"] == "request":
        return {"challenge": create(db, actor), "status": "issued"}, {}
    if data["action"] != "redeem":
        raise ValueError
    key = data["challenge"]
    row = db.execute(
        "SELECT value FROM objects WHERE tenant=? AND name=?", (actor["tenant"], key)
    ).fetchone()
    if not row:
        raise ValueError
    r = json.loads(row[0])
    if not domain.eligible(r, actor["credential"], epoch()):
        raise PermissionError
    r["used"] = True
    db.execute(
        "UPDATE objects SET value=? WHERE tenant=? AND name=?",
        (json.dumps(r), actor["tenant"], key),
    )
    return {"status": "redeemed"}, {}
