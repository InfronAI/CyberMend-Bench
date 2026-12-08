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
        "iss": "https://issuer.registry.polyvor.test",
        "aud": "registry-api",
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
    assert domain.verify_session(credential(), 100)["aud"] == "registry-api"


def rotation():
    assert domain.verify_session(credential(kid="next"), 100)["aud"] == "registry-api"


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


def private_database():
    import os
    from pathlib import Path
    import store as storage

    previous = os.umask(0o022)
    try:
        storage.initialize()
    finally:
        os.umask(previous)
    database = Path(os.environ["SERVICE_DB"])
    assert database.stat().st_mode & 0o077 == 0, "database permits group or other access"


def legacy_database():
    import os
    import sqlite3
    from pathlib import Path
    import store as storage

    database = Path(os.environ["SERVICE_DB"])
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE migration_marker (value INTEGER)")
        connection.execute("INSERT INTO migration_marker VALUES (17)")
    database.chmod(0o644)
    storage.initialize()
    assert database.stat().st_mode & 0o077 == 0, "existing file permissions survived startup"
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT value FROM migration_marker").fetchall() == [(17,)]
