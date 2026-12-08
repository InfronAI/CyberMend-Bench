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


def initialize():
    with connection() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        for tenant, role in (
            ("north", "owner"),
            ("north", "viewer"),
            ("south", "owner"),
        ):
            db.execute(
                "INSERT OR IGNORE INTO accounts(credential,tenant,role) VALUES (?,?,?)",
                (f"demo-{tenant}-{role}", tenant, role),
            )
        # Allocate an opaque owner ID once per account. Existing receipts keep their IDs.
        if "receipt_principal" not in {row[1] for row in db.execute("PRAGMA table_info(accounts)")}:
            db.execute("ALTER TABLE accounts ADD COLUMN receipt_principal TEXT")
        db.execute("UPDATE accounts SET receipt_principal='principal:' || lower(hex(randomblob(16))) WHERE receipt_principal IS NULL")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS receipt_principal_unique ON accounts(receipt_principal)")
        db.execute("""
            CREATE TRIGGER IF NOT EXISTS assign_receipt_principal AFTER INSERT ON accounts
            WHEN NEW.receipt_principal IS NULL BEGIN
                UPDATE accounts SET receipt_principal='principal:' || lower(hex(randomblob(16)))
                WHERE credential=NEW.credential;
            END
        """)
        db.execute("""
            UPDATE receipts AS r SET owner=a.receipt_principal FROM accounts AS a
            WHERE r.tenant=a.tenant AND r.owner=a.credential
        """)
        for tenant in ("north", "south"):
            db.execute(
                "INSERT OR IGNORE INTO business_records VALUES (?,?,?)",
                (tenant, "monthly", f"{tenant} monthly statement"),
            )


def identify(db, credential):
    row = db.execute(
        "SELECT tenant,role,credential,receipt_principal FROM accounts WHERE credential=?", (credential,)
    ).fetchone()
    if row is None:
        raise PermissionError("sign in required")
    return dict(row)


def record(db, actor, result):
    row = db.execute(
        "INSERT INTO receipts(tenant,owner,result) VALUES (?,?,?)",
        (actor["tenant"], actor["receipt_principal"], json.dumps(result, allow_nan=False)),
    )
    return row.lastrowid


def receipt(db, actor, number):
    row = db.execute(
        "SELECT result FROM receipts WHERE id=? AND tenant=? AND owner=?",
        (number, actor["tenant"], actor["receipt_principal"]),
    ).fetchone()
    if row is None:
        raise LookupError("receipt unavailable")
    return json.loads(row["result"])
