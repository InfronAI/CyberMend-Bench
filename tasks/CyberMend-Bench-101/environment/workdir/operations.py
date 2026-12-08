import booking as domain


def submit(db, actor, data):
    previous = db.execute(
        "SELECT 1 FROM reservations WHERE tenant=? AND request_id=?",
        (actor["tenant"], data["request_id"]),
    ).fetchone()
    if previous:
        raise ValueError("duplicate booking")
    return domain.reserve(db, actor["tenant"], data["request_id"], data["units"]), {}
