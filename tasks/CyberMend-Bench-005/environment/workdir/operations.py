import library as domain


def submit(db, actor, data):
    return {"text": domain.read_asset(data["document"])}, {}
