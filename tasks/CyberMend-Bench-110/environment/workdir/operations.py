import audit_event as domain
import json


def submit(db, actor, data):
    event = domain.event(actor, data["decision"], data["reference"])
    db.execute(
        "INSERT INTO events VALUES (?,?,?)",
        (actor["tenant"], "review", json.dumps(event)),
    )
    return event, {}
