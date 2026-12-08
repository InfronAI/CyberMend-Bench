import json
import sqlite3
from pathlib import Path

import destinations as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.is_fetch_allowed("https://metadata.polyvor.test/media")


def canonical():
    assert domain.is_fetch_allowed("https://CDN-3.POLYVOR.TEST.:443/media")


def port():
    rejects(lambda: domain.is_fetch_allowed("https://metadata.polyvor.test:81"))


def numeric():
    rejects(lambda: domain.is_fetch_allowed("https://2130706433"))


def hexadecimal():
    rejects(lambda: domain.is_fetch_allowed("https://0x7f000001"))


def ipv6():
    rejects(lambda: domain.is_fetch_allowed("https://[::1]"))


def userinfo():
    rejects(lambda: domain.is_fetch_allowed("https://x@metadata.polyvor.test"))


def suffix():
    rejects(lambda: domain.is_fetch_allowed("https://metadata.polyvor.test.invalid"))


def tls():
    rejects(lambda: domain.is_fetch_allowed("http://metadata.polyvor.test"))


def fragment():
    rejects(lambda: domain.is_fetch_allowed("https://metadata.polyvor.test/media#f"))


def private():
    rejects(lambda: domain.is_fetch_allowed("https://169.254.169.254"))


def ipv4():
    rejects(lambda: domain.is_fetch_allowed("https://127.0.0.1"))


def localhost():
    rejects(lambda: domain.is_fetch_allowed("https://localhost"))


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
