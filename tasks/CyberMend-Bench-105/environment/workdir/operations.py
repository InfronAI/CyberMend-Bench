import projection as domain


def submit(db, actor, data):
    record = {
        "tenant": actor["tenant"],
        "name": "Support",
        "email": "help@" + actor["tenant"] + ".example",
        "billing_ref": "invoice-group",
    }
    if data["format"] != "json":
        raise ValueError
    return {"contact": domain.project(record, actor["tenant"], actor["role"])}, {}
