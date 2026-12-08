import os
import sqlite3
from contextlib import closing

ACCOUNTS = {
    "demo-north-viewer": ("north", ("catalog:read",)),
    "demo-north-editor": ("north", ("catalog:read", "catalog:annotate")),
    "demo-south-viewer": ("south", ("catalog:read",)),
}


def connection():
    return closing(
        sqlite3.connect(os.environ.get("SERVICE_DB", "/tmp/release-catalog.sqlite"))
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
    protect_database(os.environ.get("SERVICE_DB", "/tmp/release-catalog.sqlite"))
    with connection() as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS releases (tenant TEXT, id TEXT, title TEXT, annotation TEXT, PRIMARY KEY (tenant,id))"
        )
        db.executemany(
            "INSERT OR IGNORE INTO releases VALUES (?,?,?,?)",
            [
                ("north", "april", "North April", "Approved on Tuesday"),
                ("south", "april", "South April", "Approved on Friday"),
            ],
        )


def release(tenant, identifier):
    with connection() as db:
        row = db.execute(
            "SELECT id,title,annotation FROM releases WHERE tenant=? AND id=?",
            (tenant, identifier),
        ).fetchone()
    return dict(zip(("id", "title", "annotation"), row)) if row else None
