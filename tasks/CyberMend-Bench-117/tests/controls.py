from policy import accepts_origin

DESKTOP = "https://desk.example.test"
MOBILE = "https://mobile.example.test"


def normal():
    assert accepts_origin([DESKTOP], [DESKTOP, MOBILE])


def registered():
    assert accepts_origin([MOBILE], [DESKTOP, MOBILE])
    assert accepts_origin([DESKTOP], [MOBILE, DESKTOP])


def singular():
    assert not accepts_origin([], [DESKTOP])
    assert not accepts_origin([DESKTOP, MOBILE], [DESKTOP, MOBILE])


def exact():
    assert not accepts_origin(["https://preview.example.test"], [DESKTOP, MOBILE])
    assert not accepts_origin([DESKTOP], [])


def single_deployment():
    assert accepts_origin([MOBILE], [MOBILE])


def private_database():
    import os
    from pathlib import Path
    import rooms as storage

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
    import rooms as storage

    database = Path(os.environ["SERVICE_DB"])
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE migration_marker (value INTEGER)")
        connection.execute("INSERT INTO migration_marker VALUES (17)")
    database.chmod(0o644)
    storage.initialize()
    assert database.stat().st_mode & 0o077 == 0, "existing file permissions survived startup"
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT value FROM migration_marker").fetchall() == [(17,)]
