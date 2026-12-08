import json
import sqlite3
from pathlib import Path

import lookup as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.build_lookup_query({"device": "member"})[1] == ["member", 25]


def stable():
    a = {"device": "member", "status": "active"}
    assert domain.build_lookup_query(a) == domain.build_lookup_query(
        dict(reversed(list(a.items())))
    )


def bound():
    a = {"device": "O'Brien select", "limit": 5}
    sql, params = domain.build_lookup_query(a)
    assert a["limit"] == 5 and a["device"] not in sql and params == [a["device"], 5]


def sort():
    rejects(lambda: domain.build_lookup_query({"sort": "other"}))


def field():
    rejects(lambda: domain.build_lookup_query({"unlisted": "a"}))


def limit():
    rejects(lambda: domain.build_lookup_query({"device": "abc", "limit": True}))


def status():
    rejects(lambda: domain.build_lookup_query({"status": "unknown"}))


def page_boundary():
    assert domain.build_lookup_query({"status": "active", "limit": 100})[1][-1] == 100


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
