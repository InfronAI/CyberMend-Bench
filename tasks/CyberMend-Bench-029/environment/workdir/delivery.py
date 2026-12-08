"""Stage a customer request for approval by an owner of the same workspace."""

import json
import re
import operations
import store


def handle(db, actor, suffix, data, headers):
    if not suffix.startswith("/drafts"):
        return None
    db.execute(
        "CREATE TABLE IF NOT EXISTS drafts (id INTEGER PRIMARY KEY, tenant TEXT, author TEXT, body TEXT, receipt INTEGER)"
    )
    if suffix == "/drafts":
        row = db.execute(
            "INSERT INTO drafts(tenant,author,body) VALUES (?,?,?)",
            (actor["tenant"], actor["credential"], json.dumps(data)),
        )
        return 202, {"draft": row.lastrowid, "state": "waiting"}, {}
    match = re.fullmatch(r"/drafts/([0-9]{1,18})/approve", suffix)
    if not match:
        raise LookupError
    if actor["role"] != "owner":
        raise PermissionError
    row = db.execute(
        "SELECT * FROM drafts WHERE id=? AND tenant=?", (int(match[1]), actor["tenant"])
    ).fetchone()
    if row is None:
        raise LookupError
    if row["receipt"] is None:
        author = store.identify(db, row["author"])
        result, _ = operations.submit(db, author, json.loads(row["body"]))
        receipt = store.record(db, author, result)
        db.execute("UPDATE drafts SET receipt=? WHERE id=?", (receipt, row["id"]))
    else:
        receipt = row["receipt"]
    return 200, {"id": receipt, "state": "approved"}, {}
