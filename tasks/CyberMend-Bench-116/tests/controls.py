from policy import permitted


def normal():
    assert permitted(["catalog:read"], ["catalog:read"])


def inherited():
    assert permitted(["catalog:read"], ["catalog:read", "catalog:annotate"])


def missing():
    assert not permitted(["catalog:read", "catalog:annotate"], ["catalog:read"])


def no_grants():
    assert not permitted(["catalog:read"], [])
    assert not permitted([], ["catalog:read"])


def editorial():
    assert permitted(["catalog:read", "catalog:annotate"], ["catalog:annotate", "catalog:read"])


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
