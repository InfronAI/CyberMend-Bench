import json
import sqlite3
from pathlib import Path

import policy_document as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def policy(*resources, **changes):
    return json.dumps(
        {
            "version": 1,
            "default_deny": True,
            "rules": [
                {"effect": "allow", "action": "read", "resource": r} for r in resources
            ],
            **changes,
        }
    )


def normal():
    assert domain.load_policy(policy("/a"))["default_deny"] is True


def order():
    assert domain.load_policy(policy("/z", "/a")) == domain.load_policy(
        policy("/a", "/z")
    )


def duplicates():
    rejects(lambda: domain.load_policy('{"version":1,"version":2}'))


def format():
    rejects(lambda: domain.load_policy("version=1"))


def default():
    rejects(lambda: domain.load_policy(policy("/a", default_deny=False)))


def schema():
    rejects(lambda: domain.load_policy(policy("/a", extra=True)))


def resources():
    rejects(lambda: domain.load_policy(policy("/../outside")))


def wildcard():
    rejects(lambda: domain.load_policy(policy("/*")))


def duplicate_rule():
    rejects(lambda: domain.load_policy(policy("/a", "/a")))


def actions():
    rejects(
        lambda: domain.load_policy(
            policy(
                "/a", rules=[{"effect": "allow", "action": "other", "resource": "/a"}]
            )
        )
    )


def non_json():
    rejects(lambda: domain.load_policy("1 + 1"))


def workflow(call, route):
    policy = {"version": 1, "default_deny": True, "rules": [
        {"effect": "deny", "action": "read", "resource": "/archive"}
    ]}
    saved = call.submit_and_read(route, {"document": json.dumps(policy)})
    url = route + "/history/" + str(saved["revision"])
    assert call("GET", url)[:2] == (200, {"policy": policy})
    assert call("GET", url, credential="demo-south-owner")[0] == 404
    assert call("GET", url, credential="demo-north-viewer")[0] == 404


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
