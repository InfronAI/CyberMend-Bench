import members as domain


def submit(db, actor, data):
    members = domain.safe_members(data["entries"])
    return {"names": [m["name"] for m in members]}, {}
