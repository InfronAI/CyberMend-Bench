import json
import sqlite3
from pathlib import Path

import signatures as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


from relay import deliver


def verify(now=1000, body=None, **changes):
    raw, headers = deliver("delivery", "north", 1000)
    headers.update(changes)
    return domain.verify_webhook(raw if body is None else body, headers, now)


def verify_payload(raw):
    import hmac, hashlib

    nonce = "demo-event-12345"
    sig = hmac.new(
        domain.SECRET.encode(), b"1000." + nonce.encode() + b"." + raw, hashlib.sha256
    ).hexdigest()
    return domain.verify_webhook(
        raw,
        {
            "content-type": "application/json",
            "x-polyvor-timestamp": "1000",
            "x-polyvor-nonce": nonce,
            "x-polyvor-signature": "sha256=" + sig,
        },
        1000,
    )


def normal():
    assert verify()["event"] == "delivery"


def window():
    assert verify(1300)["event"] == "delivery"


def stale():
    rejects(lambda: verify(1301))


def future():
    rejects(lambda: verify(699))


def signature():
    rejects(lambda: verify(**{"X-Polyvor-Signature": "invalid"}))


def body():
    rejects(lambda: verify(body=b"{}"))


def nonce():
    rejects(lambda: verify(**{"X-Polyvor-Nonce": "short"}))


def media():
    rejects(lambda: verify(**{"Content-Type": "text/plain"}))


def object():
    rejects(lambda: verify_payload(b"[]"))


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
