import json
import sqlite3
from pathlib import Path

import sessions as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


import base64, hashlib, hmac


def credential(kid="main", alg="HS256", sign=True, **changes):
    header = {"alg": alg, "typ": "JWT", "kid": kid}
    claims = {
        "iss": "https://issuer.console.polyvor.test",
        "aud": "console-api",
        "exp": 120,
        "nbf": 80,
        **changes,
    }
    fields = [
        base64.urlsafe_b64encode(json.dumps(x).encode()).decode().rstrip("=")
        for x in (header, claims)
    ]
    msg = ".".join(fields)
    secret = (
        domain.KEYS["main" if kid not in domain.KEYS else kid]
        if sign
        else "other-test-key"
    )
    return (
        msg + "." + hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    )


def normal():
    assert domain.verify_session(credential(), 100)["aud"] == "console-api"


def rotation():
    assert domain.verify_session(credential(kid="next"), 100)["aud"] == "console-api"


def issuer():
    rejects(lambda: domain.verify_session(credential(iss="other"), 100))


def audience():
    rejects(lambda: domain.verify_session(credential(aud="other"), 100))


def algorithm():
    rejects(lambda: domain.verify_session(credential(alg="other"), 100))


def key():
    rejects(lambda: domain.verify_session(credential(kid="old"), 100))


def signature():
    rejects(lambda: domain.verify_session(credential(sign=False), 100))


def expiry():
    rejects(lambda: domain.verify_session(credential(exp=100), 100))


def early():
    rejects(lambda: domain.verify_session(credential(nbf=101), 100))


def types():
    rejects(lambda: domain.verify_session(credential(nbf=False), 100))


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
