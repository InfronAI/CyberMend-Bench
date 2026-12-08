import credentials as domain
import json


def submit(db, actor, data):
    r = domain.store_password(data["account"], data["password"])
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
        (actor["tenant"], "credential:" + data["account"], json.dumps(r)),
    )
    return {"version": r["version"], "account": r["username"]}, {}
