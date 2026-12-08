import json
import sqlite3
from pathlib import Path

import meter as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.debit(10, 2) == 8


def exhaust():
    assert domain.debit(3, 3) == 0


def over():
    rejects(lambda: domain.debit(3, 4))


def zero():
    rejects(lambda: domain.debit(3, 0))


def negative():
    rejects(lambda: domain.debit(3, -1))


def boolean():
    rejects(lambda: domain.debit(3, True))


def workflow(call, route):
    assert call("POST", route, {"units": 2})[1]["result"]["remaining"] == 6
    assert (
        call("POST", route, {"units": 2}, "demo-south-owner")[1]["result"]["remaining"]
        == 8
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
