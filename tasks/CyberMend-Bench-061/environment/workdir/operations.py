import json
import os
import time
from pathlib import Path

import signatures as domain
from relay import deliver


def current_time():
    clock = os.environ.get("SERVICE_CLOCK_FILE")
    return int(Path(clock).read_text()) if clock else int(time.time())


def submit(db, actor, data):
    now = current_time()
    operation = data.get("operation", "send")
    if operation not in {"send", "enqueue", "release"}:
        raise ValueError("unknown delivery operation")
    if operation in {"enqueue", "release"}:
        db.execute(
            "CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "owner TEXT NOT NULL, tenant TEXT NOT NULL, body BLOB NOT NULL, headers TEXT NOT NULL)"
        )
    if operation == "release":
        message_id = data["message_id"]
        if type(message_id) is not int or message_id < 1:
            raise ValueError("invalid message ID")
        row = db.execute(
            "SELECT body,headers FROM outbox WHERE id=? AND tenant=? AND owner=?",
            (message_id, actor["tenant"], actor["credential"]),
        ).fetchone()
        if row is None:
            raise LookupError("no queued delivery")
        body, headers = row["body"], json.loads(row["headers"])
    else:
        event = data["event"]
        if not isinstance(event, str) or not event:
            raise ValueError("expected event name")
        body, headers = deliver(event, actor["tenant"], now)
        if operation == "enqueue":
            row = db.execute(
                "INSERT INTO outbox(owner,tenant,body,headers) VALUES (?,?,?,?)",
                (actor["credential"], actor["tenant"], body, json.dumps(headers)),
            )
            return {"message_id": row.lastrowid, "state": "queued"}, {}
    result = domain.verify_webhook(body, headers, now)
    db.execute(
        "INSERT INTO events VALUES (?,?,?)",
        (actor["tenant"], result["event"], "received"),
    )
    if operation == "release":
        db.execute("DELETE FROM outbox WHERE id=?", (message_id,))
    return {"event": result["event"]}, {}
