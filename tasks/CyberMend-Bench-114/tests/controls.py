import json
import sqlite3
from pathlib import Path

import partner_records as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


R = {"version": 1, "sku": "AA", "units": 3}


def normal():
    assert domain.normalize(R)["stock"] == 3


def versions():
    assert domain.normalize(dict(R, version=2)) == domain.normalize(R)


def unknown():
    rejects(lambda: domain.normalize(dict(R, version=3)))


def fields():
    rejects(lambda: domain.normalize(dict(R, secret=True)))


def negative():
    rejects(lambda: domain.normalize(dict(R, units=-1)))


def overflow():
    rejects(lambda: domain.normalize(dict(R, units=2000)))


def sku():
    rejects(lambda: domain.normalize(dict(R, sku="")))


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
