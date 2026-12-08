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


def initialize():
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
