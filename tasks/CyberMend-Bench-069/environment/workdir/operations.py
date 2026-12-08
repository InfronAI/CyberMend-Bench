import uploads as domain


def submit(db, actor, data):
    r = domain.validate_upload(data["name"], data["content"], data["type"])
    return r, {}
