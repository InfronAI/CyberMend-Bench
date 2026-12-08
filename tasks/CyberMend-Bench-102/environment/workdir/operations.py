import session_state as domain


def submit(db, actor, data):
    label = actor["credential"] + ":" + data["device"]
    row = db.execute(
        "SELECT value FROM objects WHERE tenant=? AND name=?", (actor["tenant"], label)
    ).fetchone()
    state = domain.transition(row[0] if row else None, data["action"])
    db.execute(
        "INSERT OR REPLACE INTO objects VALUES (?,?,?)", (actor["tenant"], label, state)
    )
    return {"state": state}, {}
