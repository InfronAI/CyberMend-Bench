import destinations as domain


def submit(db, actor, data):
    url = data["destination"]
    if not domain.is_fetch_allowed(url):
        raise ValueError("unsupported destination")
    return {"destination": url}, {}
