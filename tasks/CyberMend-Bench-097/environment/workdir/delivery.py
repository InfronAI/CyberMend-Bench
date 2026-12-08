"""Persist deduplication keys and results in one transaction."""

import hashlib
import json
import re
import operations
import store


def handle(db, actor, suffix, data, headers):
    key = headers.get("Idempotency-Key")
    if suffix or key is None:
        return None
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", key):
        raise ValueError("invalid idempotency key")
    db.execute(
        "CREATE TABLE IF NOT EXISTS replays (owner TEXT, name TEXT, digest TEXT, receipt INTEGER, response_headers TEXT, PRIMARY KEY(owner,name))"
    )
    digest = hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    owner = actor["credential"]
    row = db.execute(
        "SELECT digest,receipt,response_headers FROM replays WHERE owner=? AND name=?",
        (owner, key),
    ).fetchone()
    if row is not None:
        if row["digest"] != digest:
            return 409, {"error": "conflicting request"}, {}
        receipt = row["receipt"]
        return (
            200,
            {"id": receipt, "result": store.receipt(db, actor, receipt)},
            json.loads(row["response_headers"]),
        )
    result, response_headers = operations.submit(db, actor, data)
    receipt = store.record(db, actor, result)
    db.execute(
        "INSERT INTO replays VALUES (?,?,?,?,?)",
        (owner, key, digest, receipt, json.dumps(response_headers)),
    )
    return 201, {"id": receipt, "result": result}, response_headers
