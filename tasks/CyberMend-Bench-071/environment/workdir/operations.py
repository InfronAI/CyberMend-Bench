import rules as domain


def submit(db, actor, data):
    return {"matched": domain.evaluate_rule(data["rule"], data["facts"])}, {}
