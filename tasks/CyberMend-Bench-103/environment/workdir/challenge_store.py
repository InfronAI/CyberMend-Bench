import json, secrets
from service_time import epoch


def create(db, account):
    now = epoch()
    key = secrets.token_urlsafe(18)
    record = {
        "account": account["credential"],
        "created": now,
        "expires": now + 300,
        "used": False,
    }
    db.execute(
        "INSERT INTO objects VALUES (?,?,?)",
        (account["tenant"], key, json.dumps(record)),
    )
    return key
