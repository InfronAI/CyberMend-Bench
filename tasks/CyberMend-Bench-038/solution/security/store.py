"""SQLite transactions shared by the customer API and its workers."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path(os.environ.get("SERVICE_DB", "/tmp/workspace-service.sqlite3"))
SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    credential TEXT PRIMARY KEY, tenant TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, owner TEXT NOT NULL, result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS business_records (
    tenant TEXT NOT NULL, slug TEXT NOT NULL, title TEXT NOT NULL,
    PRIMARY KEY (tenant, slug));
CREATE TABLE IF NOT EXISTS policy_revisions (
    tenant TEXT NOT NULL, owner TEXT NOT NULL, revision INTEGER NOT NULL, document TEXT NOT NULL,
    PRIMARY KEY(tenant, owner, revision));
CREATE TABLE IF NOT EXISTS reservations (
    tenant TEXT NOT NULL, request_id TEXT NOT NULL, units INTEGER NOT NULL,
    PRIMARY KEY (tenant, request_id));
CREATE TABLE IF NOT EXISTS events (
    tenant TEXT NOT NULL, name TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS objects (
    tenant TEXT NOT NULL, name TEXT NOT NULL, value TEXT NOT NULL,
    PRIMARY KEY (tenant, name));
"""


@contextmanager
def connection():
    db = sqlite3.connect(DB, timeout=8)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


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
    protect_database(DB)
    with connection() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        for tenant, role in (
            ("north", "owner"),
            ("north", "viewer"),
            ("south", "owner"),
        ):
            db.execute(
                "INSERT OR IGNORE INTO accounts VALUES (?,?,?)",
                (f"demo-{tenant}-{role}", tenant, role),
            )
        for tenant in ("north", "south"):
            db.execute(
                "INSERT OR IGNORE INTO business_records VALUES (?,?,?)",
                (tenant, "monthly", f"{tenant} monthly statement"),
            )


def identify(db, credential):
    row = db.execute(
        "SELECT tenant,role,credential FROM accounts WHERE credential=?", (credential,)
    ).fetchone()
    if row is None:
        raise PermissionError("sign in required")
    return dict(row)


def record(db, actor, result):
    row = db.execute(
        "INSERT INTO receipts(tenant,owner,result) VALUES (?,?,?)",
        (actor["tenant"], actor["credential"], json.dumps(result, allow_nan=False)),
    )
    return row.lastrowid


def receipt(db, actor, number):
    row = db.execute(
        "SELECT result FROM receipts WHERE id=? AND tenant=? AND owner=?",
        (number, actor["tenant"], actor["credential"]),
    ).fetchone()
    if row is None:
        raise LookupError("receipt unavailable")
    return json.loads(row["result"])
