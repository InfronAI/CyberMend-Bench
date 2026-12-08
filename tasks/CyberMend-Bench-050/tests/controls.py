import json
import sqlite3
from pathlib import Path

import members as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.safe_members([{"name": "guide.txt", "size": 4}])[0]["size"] == 4


def directory():
    assert domain.safe_members([{"name": "docs", "type": "dir"}])[0]["mode"] == 0o755


def traversal():
    rejects(lambda: domain.safe_members([{"name": "../entry"}]))


def absolute():
    rejects(lambda: domain.safe_members([{"name": "/entry"}]))


def symlink():
    rejects(lambda: domain.safe_members([{"name": "entry", "type": "symlink"}]))


def hardlink():
    rejects(lambda: domain.safe_members([{"name": "entry", "type": "hardlink"}]))


def device():
    rejects(lambda: domain.safe_members([{"name": "entry", "type": "device"}]))


def size():
    rejects(lambda: domain.safe_members([{"name": "entry", "size": 2000001}]))


def mode():
    rejects(lambda: domain.safe_members([{"name": "entry", "mode": 2541}]))


def linkname():
    rejects(lambda: domain.safe_members([{"name": "entry", "linkname": "target"}]))


def dirsize():
    rejects(lambda: domain.safe_members([{"name": "entry", "type": "dir", "size": 2}]))


def duplicate():
    rejects(lambda: domain.safe_members([{"name": "a/b"}, {"name": "a\\b"}]))


def drive():
    rejects(lambda: domain.safe_members([{"name": "C:/data"}]))


def mixed():
    rejects(lambda: domain.safe_members([{"name": "docs\\\\..\\\\outside"}]))


def nested():
    rejects(lambda: domain.safe_members([{"name": "a/b/../../out"}]))


def empty():
    rejects(lambda: domain.safe_members([{"name": ""}]))


def null():
    rejects(lambda: domain.safe_members([{"name": "abc\x00"}]))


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
