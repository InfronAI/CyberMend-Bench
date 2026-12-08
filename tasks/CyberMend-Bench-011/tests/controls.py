import json
import sqlite3
from pathlib import Path

import markup as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert "July" in domain.render_comment(
        "Ada", "July", "https://comment.polyvor.test/news"
    )


def canonical():
    assert "Ada" in domain.render_comment(
        "Ada", "July", "https://COMMENT.POLYVOR.TEST:443/story"
    )


def encoding():
    result = domain.render_comment(
        "A&B", "<notice>", "https://comment.polyvor.test/news?a=1&b=2"
    )
    assert "A&amp;B" in result and "&lt;notice&gt;" in result and "&amp;b=2" in result


def scheme():
    rejects(lambda: domain.render_comment("A", "B", "http://comment.polyvor.test"))


def relative():
    rejects(lambda: domain.render_comment("A", "B", "//comment.polyvor.test"))


def external():
    rejects(lambda: domain.render_comment("A", "B", "https://example.invalid"))


def userinfo():
    rejects(lambda: domain.render_comment("A", "B", "https://a@comment.polyvor.test"))


def fragment():
    rejects(
        lambda: domain.render_comment(
            "A", "B", "https://comment.polyvor.test/news#section"
        )
    )


def private_receipt():
    import io
    from email.message import Message
    import server
    import store

    store.initialize()
    credential = "demo-north-owner"
    with store.connection() as db:
        actor = store.identify(db, credential)
        number = store.record(db, actor, {"status": "ready"})
    handler = object.__new__(server.Handler)
    handler.command = "GET"
    handler.path = server.ROUTE + "/" + str(number)
    handler.headers = Message()
    handler.headers["Authorization"] = "Bearer " + credential
    handler.wfile = io.BytesIO()
    headers = Message()
    statuses = []
    handler.send_response = statuses.append
    handler.send_header = headers.add_header
    handler.end_headers = lambda: None
    handler.do_GET()
    assert statuses == [200]
    directives = {part.strip().lower() for v in headers.get_all("Cache-Control", []) for part in v.split(",")}
    assert "no-store" in directives, "private receipt lacks an explicit no-store directive"
