import return_paths as domain


def submit(db, actor, data):
    p = domain.safe_redirect(data["return_to"])
    return {"location": p}, {"Location": p}
