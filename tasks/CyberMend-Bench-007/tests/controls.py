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
    assert domain.build_lookup_query({"email": "member"})[1] == ["member", 25]


def stable():
    a = {"email": "member", "status": "active"}
    assert domain.build_lookup_query(a) == domain.build_lookup_query(
        dict(reversed(list(a.items())))
    )


def bound():
    a = {"email": "O'Brien select", "limit": 5}
    sql, params = domain.build_lookup_query(a)
    assert a["limit"] == 5 and a["email"] not in sql and params == [a["email"], 5]


def sort():
    rejects(lambda: domain.build_lookup_query({"sort": "other"}))


def field():
    rejects(lambda: domain.build_lookup_query({"unlisted": "a"}))


def limit():
    rejects(lambda: domain.build_lookup_query({"email": "abc", "limit": True}))


def status():
    rejects(lambda: domain.build_lookup_query({"status": "unknown"}))


def page_size():
    assert domain.build_lookup_query({"status": "active", "limit": 7})[1][-1] == 7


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
