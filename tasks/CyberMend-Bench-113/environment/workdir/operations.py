import versions as domain


def submit(db, actor, data):
    if not domain.active(data["version"], int(data["at"])):
        raise ValueError
    return {"version": data["version"], "state": "available"}, {}
