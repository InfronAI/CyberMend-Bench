import os
import sqlite3
from contextlib import closing

SESSIONS = {"demo-north-owner": "north", "demo-south-owner": "south"}


def connection():
    return closing(
        sqlite3.connect(os.environ.get("SERVICE_DB", "/tmp/dispatch-room.sqlite"))
    )


def protect_database(path):
    """Secure the main file before SQLite opens it and repair existing journal files."""
    import os
    import stat

    for suffix in ("", "-wal", "-shm", "-journal"):
        filename = os.fspath(path) + suffix
        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            fd = os.open(filename, flags if suffix else flags | os.O_CREAT, 0o600)
        except FileNotFoundError:
            if suffix:
                continue
            raise
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1:
                raise PermissionError("service storage must be a private regular file")
            os.fchmod(fd, 0o600)
        finally:
            os.close(fd)


def initialize():
    protect_database(os.environ.get("SERVICE_DB", "/tmp/dispatch-room.sqlite"))
    with connection() as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS updates (workspace TEXT, room TEXT, seq INTEGER, message TEXT, PRIMARY KEY(workspace,room,seq))"
        )
        db.executemany(
            "INSERT OR IGNORE INTO updates VALUES (?,?,?,?)",
            [
                ("north", "shift", 1, "North handover"),
                ("north", "shift", 2, "North dispatch ready"),
                ("south", "shift", 1, "South handover"),
                ("south", "shift", 2, "South dispatch ready"),
            ],
        )


def updates(workspace, room, cursor):
    if room != "shift" or type(cursor) is not int or not 0 <= cursor <= 2**31 - 1:
        raise ValueError("invalid subscription")
    with connection() as db:
        rows = db.execute(
            "SELECT seq,message FROM updates WHERE workspace=? AND room=? AND seq>? ORDER BY seq LIMIT 32",
            (workspace, room, cursor),
        ).fetchall()
    return [{"seq": seq, "message": message} for seq, message in rows]
