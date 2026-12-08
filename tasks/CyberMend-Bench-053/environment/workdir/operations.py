import origins as domain


def submit(db, actor, data):
    h = domain.build_cors_response(data["origin"], data["method"], data.get("headers"))
    return {"allowed": True}, h
