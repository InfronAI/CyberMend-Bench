import markup as domain


def submit(db, actor, data):
    return {
        "html": domain.render_notification(data["byline"], data["text"], data["link"])
    }, {}
