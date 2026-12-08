import os
import sqlite3
from contextlib import closing

SESSIONS = {"demo-north-owner": "north", "demo-south-owner": "south"}


def connection():
    return closing(
        sqlite3.connect(os.environ.get("SERVICE_DB", "/tmp/dispatch-room.sqlite"))
    )


def initialize():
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
