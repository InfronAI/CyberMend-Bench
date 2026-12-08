import meter as domain


def submit(db, actor, data):
    row = db.execute(
        "SELECT value FROM objects WHERE tenant=? AND name='balance'",
        (actor["tenant"],),
    ).fetchone()
    remaining = domain.debit(int(row[0]) if row else 10, data["units"])
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)",
        (actor["tenant"], "balance", str(remaining)),
    )
    return {"remaining": remaining}, {}
