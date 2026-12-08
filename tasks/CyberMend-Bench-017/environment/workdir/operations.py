import jobspec as domain


def submit(db, actor, data):
    p = domain.build_archive_args(data["project"], data["source"], data["compression"])
    return {"project": data["project"], "format": data["compression"], "plan": p}, {}
