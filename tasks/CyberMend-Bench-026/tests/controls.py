import json
import sqlite3
from pathlib import Path

import credentials as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    r = domain.store_password("sample", "Orange River extra 9")
    assert domain.verify_password(r, "Orange River extra 9")


def salts():
    a, b = [domain.store_password("sample", "Orange River extra 9") for _ in range(2)]
    assert a["salt"] != b["salt"] and a["password_hash"] != b["password_hash"]


def storage():
    import hashlib

    p = "Orange River extra 9"
    r = domain.store_password("sample", p)
    assert (
        r["version"] == 2
        and r["scheme"] == "pbkdf2_sha256"
        and p not in str(r)
        and r["iterations"] >= 120000
    )
    assert (
        hashlib.pbkdf2_hmac(
            "sha256",
            (domain.PEPPER + ":" + p).encode(),
            r["salt"].encode(),
            r["iterations"],
        ).hex()
        == r["password_hash"]
    )
    assert not domain.verify_password(
        r, "Wrong River extra 9"
    ) and not domain.verify_password(dict(r, version=0), p)


def short():
    rejects(lambda: domain.store_password("mark", "short"))


def username():
    rejects(lambda: domain.store_password("Bad Name", "Orange River extra 9"))


def predictable():
    rejects(lambda: domain.store_password("sample", "prefix sample suffix"))


def common():
    rejects(lambda: domain.store_password("mark", "correcthorsebattery"))
