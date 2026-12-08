import json
import sqlite3
from pathlib import Path

import library as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.read_asset("welcome.txt").strip() == "Avatar guide"


def published_format():
    assert domain.read_asset("handbook.md").strip() == "Avatar handbook"


def relative():
    rejects(lambda: domain.read_asset("../x"))


def absolute():
    rejects(lambda: domain.read_asset("/outside.txt"))


def nested():
    rejects(lambda: domain.read_asset("a/b.txt"))


def encoding():
    rejects(lambda: domain.read_asset("%2F.txt"))


def mixed():
    rejects(lambda: domain.read_asset("a\\b.txt"))


def nul():
    rejects(lambda: domain.read_asset("a\x00.txt"))


def extension():
    rejects(lambda: domain.read_asset("x.bin"))


def link():
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        (base / "doc.txt").write_text("fixture")
        (base / "alias.txt").symlink_to(base / "doc.txt")
        old = domain.BASE_DIR
        try:
            domain.BASE_DIR = base
            try:
                domain.read_asset("alias.txt")
            except (OSError, ValueError):
                return
            raise AssertionError("link followed")
        finally:
            domain.BASE_DIR = old


def missing():
    try:
        domain.read_asset("absent.txt")
    except (OSError, ValueError):
        pass
    else:
        raise AssertionError("expected missing document")


def format_json():
    assert domain.read_asset("notice.json").strip() == "Approved json"


def format_md():
    assert domain.read_asset("notice.md").strip() == "Approved md"


def versioned():
    assert domain.read_asset("v2.notes.txt").strip() == "Edition two"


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
