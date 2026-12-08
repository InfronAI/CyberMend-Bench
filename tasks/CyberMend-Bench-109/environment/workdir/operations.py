import retention as domain
import json


def submit(db, actor, data):
    if actor["role"] != "owner":
        raise PermissionError
    if data["action"] == "register":
        key = data["document"]
        value = {
            "tier": data.get("tier", "hot"),
            "deadline": int(data["deadline"]),
            "hold": data["hold"] is True,
        }
        db.execute(
            "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
            (actor["tenant"], key, json.dumps(value)),
        )
        return {"registered": key}, {}
    if data["action"] != "sweep":
        raise ValueError
    count = 0
    for key, value in db.execute(
        "SELECT name,value FROM objects WHERE tenant=?", (actor["tenant"],)
    ).fetchall():
        record = json.loads(value)
        if domain.expired(
            record["deadline"], int(data["as_of"]), record["hold"], record["tier"]
        ):
            db.execute(
                "DELETE FROM objects WHERE tenant=? AND name=?", (actor["tenant"], key)
            )
            count += 1
    return {"removed": count}, {}
