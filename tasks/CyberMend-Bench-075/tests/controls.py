import json
import sqlite3
from pathlib import Path

import rules as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.evaluate_rule("amount >= 3", {"amount": 5})


def membership():
    assert domain.evaluate_rule('region not in ["east"]', {"region": "west"})


def false_result():
    assert not domain.evaluate_rule("amount > 8", {"amount": 2})


def attribute():
    rejects(
        lambda: domain.evaluate_rule("region.name", {"region": "east", "amount": 2})
    )


def arithmetic():
    rejects(lambda: domain.evaluate_rule("amount + 1", {"region": "east", "amount": 2}))


def method():
    rejects(
        lambda: domain.evaluate_rule("len(region)", {"region": "east", "amount": 2})
    )


def iteration():
    rejects(
        lambda: domain.evaluate_rule(
            "[x for x in region]", {"region": "east", "amount": 2}
        )
    )


def field():
    rejects(lambda: domain.evaluate_rule("other", {"region": "east", "amount": 2}))


def context():
    rejects(lambda: domain.evaluate_rule("amount == 1", {"amount": 1, "unknown": 2}))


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
