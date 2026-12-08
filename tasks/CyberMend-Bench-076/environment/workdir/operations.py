import messages as domain


def submit(db, actor, data):
    return {"preview": domain.render_template(data["template"], data["fields"])}, {}
