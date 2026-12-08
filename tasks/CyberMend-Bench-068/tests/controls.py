import json
import sqlite3
from pathlib import Path

import uploads as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.validate_upload("entry.json", "{}", "application/json")["size"] == 2


def schema():
    assert (
        domain.validate_upload("guide.json", '{"version":1}', "application/json")[
            "filename"
        ]
        == "guide.json"
    )


def image():
    import hashlib

    raw = bytes.fromhex("89504e470d0a1a0a") + b"fixture"
    r = domain.validate_upload("a.png", raw, "image/png")
    assert r["sha256"] == hashlib.sha256(raw).hexdigest() and r["size"] == len(raw)


def name():
    rejects(lambda: domain.validate_upload(*["../bad.json", "{}", "application/json"]))


def suffix():
    rejects(lambda: domain.validate_upload(*["bad.exe.json", "{}", "application/json"]))


def magic():
    rejects(lambda: domain.validate_upload(*["x.png", "text", "image/png"]))


def mime():
    rejects(lambda: domain.validate_upload(*["x.json", "{}", "text/plain"]))


def schema_fields():
    rejects(
        lambda: domain.validate_upload(*["x.json", '{"other":2}', "application/json"])
    )


def size():
    rejects(
        lambda: domain.validate_upload("x.json", b"x" * 1000001, "application/json")
    )


def active_content():
    rejects(
        lambda: domain.validate_upload(
            "a.png", bytes.fromhex("89504e470d0a1a0a") + b"#!/fixture", "image/png"
        )
    )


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
