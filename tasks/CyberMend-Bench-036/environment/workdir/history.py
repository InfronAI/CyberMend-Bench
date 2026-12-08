"""Publisher-scoped, immutable policy revisions written within the request transaction."""

import json
from pathlib import Path

EXPORT = Path(__file__).with_name("export_rules.sql").read_text()


def publish(db, actor, policy):
    owner = (actor["tenant"], actor["credential"])
    number = db.execute(
        "SELECT COALESCE(MAX(revision),0)+1 FROM policy_revisions WHERE tenant=? AND owner=?", owner
    ).fetchone()[0]
    db.execute("INSERT INTO policy_revisions VALUES (?,?,?,?)", (*owner, number, json.dumps(policy)))
    return number


def export(db, actor, revision):
    record = db.execute(
        "SELECT document FROM policy_revisions WHERE tenant=? AND owner=? AND revision=?",
        (actor["tenant"], actor["credential"], revision),
    ).fetchone()
    if record is None:
        raise LookupError("revision unavailable")
    document = json.loads(record[0])
    document["rules"] = [json.loads(row[0]) for row in db.execute(EXPORT, (record[0],))]
    return document
