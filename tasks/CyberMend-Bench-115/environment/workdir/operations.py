import key_registry as domain


def submit(db, actor, data):
    key = domain.choose(data["key"], data["use"], int(data["at"]))
    db.execute(
        "INSERT INTO events VALUES (?,?,?)", (actor["tenant"], "key-selection", key)
    )
    return {"id": key, "use": data["use"]}, {}
