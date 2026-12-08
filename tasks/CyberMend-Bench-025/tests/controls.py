import json
import sqlite3
from pathlib import Path

import destinations as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.is_fetch_allowed("https://callback.polyvor.test/media")


def canonical():
    assert domain.is_fetch_allowed("https://CDN-5.POLYVOR.TEST.:443/media")


def port():
    rejects(lambda: domain.is_fetch_allowed("https://callback.polyvor.test:81"))


def numeric():
    rejects(lambda: domain.is_fetch_allowed("https://2130706433"))


def hexadecimal():
    rejects(lambda: domain.is_fetch_allowed("https://0x7f000001"))


def ipv6():
    rejects(lambda: domain.is_fetch_allowed("https://[::1]"))


def userinfo():
    rejects(lambda: domain.is_fetch_allowed("https://x@callback.polyvor.test"))


def suffix():
    rejects(lambda: domain.is_fetch_allowed("https://callback.polyvor.test.invalid"))


def tls():
    rejects(lambda: domain.is_fetch_allowed("http://callback.polyvor.test"))


def fragment():
    rejects(lambda: domain.is_fetch_allowed("https://callback.polyvor.test/media#f"))


def private():
    rejects(lambda: domain.is_fetch_allowed("https://169.254.169.254"))


def ipv4():
    rejects(lambda: domain.is_fetch_allowed("https://127.0.0.1"))


def localhost():
    rejects(lambda: domain.is_fetch_allowed("https://localhost"))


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
