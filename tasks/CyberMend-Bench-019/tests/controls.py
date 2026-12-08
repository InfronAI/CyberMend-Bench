import json
import sqlite3
from pathlib import Path

import jobspec as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.build_snapshot_args("demo")["argv"][0] == "tar"


def environment():
    assert domain.build_snapshot_args("project-two", "release", "xz")["env"] == {
        "LANG": "C.UTF-8",
        "PATH": "/usr/bin:/bin",
    }


def argv():
    p = domain.build_snapshot_args("project-two", "release", "xz")
    assert (
        p["shell"] is False
        and p["cwd"] == "/srv/projects/project-two"
        and p["argv"] == ["tar", "-cJf", "/tmp/project-two.txz", "release"]
    )


def project():
    rejects(lambda: domain.build_snapshot_args(*["bad name"]))


def source():
    rejects(lambda: domain.build_snapshot_args(*["demo", "../other"]))


def compression():
    rejects(lambda: domain.build_snapshot_args(*["demo", "dist", "zip"]))


def punctuation():
    rejects(lambda: domain.build_snapshot_args("x;y", "dist"))


def marker():
    rejects(lambda: domain.build_snapshot_args("project$", "dist"))


def segment():
    rejects(lambda: domain.build_snapshot_args("../project", "dist"))


def option():
    rejects(lambda: domain.build_snapshot_args("demo", "-v"))


def blank():
    rejects(lambda: domain.build_snapshot_args("", "dist"))


def public_tree():
    p = domain.build_snapshot_args("release-2", "public", "gz")
    assert (
        p["argv"] == ["tar", "-czf", "/tmp/release-2.tgz", "public"]
        and p["shell"] is False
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
