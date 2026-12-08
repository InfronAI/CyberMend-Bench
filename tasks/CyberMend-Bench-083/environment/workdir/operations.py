import representations as domain


def submit(db, actor, data):
    lang = data["language"]
    key = domain.cache_key(
        "GET", data["path"], {"host": "profile.polyvor.test", "accept-language": lang}
    )
    row = db.execute(
        "SELECT value FROM objects WHERE tenant=? AND name=?", (actor["tenant"], key)
    ).fetchone()
    if row is None:
        db.execute("INSERT INTO objects VALUES (?,?,?)", (actor["tenant"], key, lang))
    return {"language": row[0] if row else lang, "cached": row is not None}, {}
