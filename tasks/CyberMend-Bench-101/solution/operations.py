import booking as domain


def submit(db, actor, data):
    return domain.reserve(db, actor["tenant"], data["request_id"], data["units"]), {}
