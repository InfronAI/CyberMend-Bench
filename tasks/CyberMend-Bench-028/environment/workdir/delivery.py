"""Durable work items. A retry returns the previously committed receipt."""

import json
import re
import operations
import store


def handle(db, actor, suffix, data, headers):
    if not suffix.startswith("/jobs"):
        return None
    db.execute(
        "CREATE TABLE IF NOT EXISTS work_items (id INTEGER PRIMARY KEY, owner TEXT, request TEXT, receipt INTEGER)"
    )
    if suffix == "/jobs":
        row = db.execute(
            "INSERT INTO work_items(owner,request) VALUES (?,?)",
            (actor["credential"], json.dumps(data)),
        )
        return 202, {"job": row.lastrowid, "state": "queued"}, {}
    match = re.fullmatch(r"/jobs/([0-9]{1,18})/run", suffix)
    if not match:
        raise LookupError
    row = db.execute(
        "SELECT * FROM work_items WHERE id=? AND owner=?",
        (int(match[1]), actor["credential"]),
    ).fetchone()
    if row is None:
        raise LookupError
    if row["receipt"] is not None:
        return 200, {"id": row["receipt"], "state": "completed"}, {}
    result, _ = operations.submit(db, actor, json.loads(row["request"]))
    receipt = store.record(db, actor, result)
    db.execute("UPDATE work_items SET receipt=? WHERE id=?", (receipt, row["id"]))
    return 200, {"id": receipt, "state": "completed"}, {}
