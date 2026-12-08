import json
import sqlite3
from pathlib import Path

import forwarding as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.normalize_proxy_headers([("Content-Length", "4")]) == {
        "content-length": "4"
    }


def preferences():
    assert domain.normalize_proxy_headers(
        [("Accept-Language", "fr"), ("accept-language", "en")]
    ) == {"accept-language": "fr, en"}


def singleton():
    rejects(lambda: domain.normalize_proxy_headers([["Host", "a"], ["Host", "a"]]))


def length():
    rejects(lambda: domain.normalize_proxy_headers([["Content-Length", "01"]]))


def framing():
    rejects(
        lambda: domain.normalize_proxy_headers(
            [["Content-Length", "5"], ["Transfer-Encoding", "chunked"]]
        )
    )


def coding():
    rejects(lambda: domain.normalize_proxy_headers([["Transfer-Encoding", "unknown"]]))


def name():
    rejects(lambda: domain.normalize_proxy_headers([["Bad Name", "x"]]))


def line():
    rejects(lambda: domain.normalize_proxy_headers([["Host", "a\nb"]]))


def duplicate_length():
    rejects(
        lambda: domain.normalize_proxy_headers(
            [("Content-Length", "1"), ("Content-Length", "2")]
        )
    )


def workflow(call, route):
    code, result, headers = call("POST", route, {"languages": ["fr"]})
    assert (
        code == 201
        and result["result"]["language"] == "fr"
        and headers["Vary"] == "Accept-Language"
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
