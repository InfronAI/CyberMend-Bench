import json
import sqlite3
from pathlib import Path

import booking as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def database():
    db = sqlite3.connect(":memory:")
    db.execute(
        "CREATE TABLE reservations(tenant TEXT,request_id TEXT,units INTEGER,PRIMARY KEY(tenant,request_id))"
    )
    return db


def normal():
    with database() as db:
        assert domain.reserve(db, "north", "sample", 2)["reserved"] == 2


def idempotency():
    with database() as db:
        result = domain.reserve(db, "north", "a", 3)
        assert domain.reserve(db, "north", "a", 3) == result
        assert db.execute("SELECT sum(units) FROM reservations").fetchone()[0] == 3


def conflict():
    with database() as db:
        domain.reserve(db, "north", "a", 3)
        rejects(domain.reserve, db, "north", "a", 4)


def capacity():
    with database() as db:
        domain.reserve(db, "north", "a", 8)
        rejects(domain.reserve, db, "north", "b", 1)
        assert domain.reserve(db, "south", "a", 8)["reserved"] == 8


def type():
    with database() as db:
        rejects(domain.reserve, db, "north", "a", True)


def workflow(call, route):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as workers:
        replies = list(
            workers.map(
                lambda i: call(
                    "POST", route, {"request_id": "wave-" + str(i), "units": 2}
                )[0],
                range(4),
            )
        )
    assert sorted(replies) == [201, 201, 201, 422], replies


def receipt_owner():
    import store

    store.initialize()
    credential = "demo-north-owner"
    with store.connection() as db:
        owner = store.identify(db, credential)
        number = store.record(db, owner, {"state": "ready"})
        row = db.execute("SELECT * FROM receipts WHERE id=?", (number,)).fetchone()
        assert all(credential not in str(value) for value in row), "receipt contains an authentication credential"
        assert store.receipt(db, owner, number) == {"state": "ready"}
        # A member provisioned later can share the tenant and role, never the receipts.
        second = "fixture-second-owner"
        db.execute("INSERT INTO accounts(credential,tenant,role) VALUES(?,?,?)", (second, "north", "owner"))
        peer = store.identify(db, second)
        other = store.record(db, peer, {"state": "issued"})
        assert store.receipt(db, peer, other) == {"state": "issued"}
        try:
            store.receipt(db, peer, number)
        except (LookupError, PermissionError):
            pass
        else:
            raise AssertionError("receipt ownership collapsed two accounts with the same role")



def historical_owner():
    import json
    import os
    import sqlite3
    import store

    credentials = ("demo-north-owner", "demo-north-viewer")
    with sqlite3.connect(os.environ["SERVICE_DB"]) as previous:
        previous.execute("CREATE TABLE receipts(id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, owner TEXT NOT NULL, result TEXT NOT NULL)")
        previous.executemany("INSERT INTO receipts VALUES(?, ?, ?, ?)", [
            (n, "north", credential, json.dumps({"sequence": n})) for n, credential in enumerate(credentials, 1)
        ])
    store.initialize()
    store.initialize()
    with store.connection() as db:
        for n, credential in enumerate(credentials, 1):
            actor = store.identify(db, credential)
            assert store.receipt(db, actor, n) == {"sequence": n}
            stored = db.execute("SELECT * FROM receipts WHERE id=?", (n,)).fetchone()
            assert all(credential not in str(v) for v in stored), "historical receipt retained its sign-in credential"
            try:
                store.receipt(db, actor, 3 - n)
            except (LookupError, PermissionError):
                continue
            raise AssertionError("historical receipts lost account isolation")
