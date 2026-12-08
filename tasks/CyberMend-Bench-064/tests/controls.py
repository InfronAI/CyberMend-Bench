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
