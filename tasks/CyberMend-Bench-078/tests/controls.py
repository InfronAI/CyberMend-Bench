import json
import sqlite3
from pathlib import Path

import messages as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.render_template("Hello {{name}}", {"name": "Ada"}) == "Hello Ada"


def quotes():
    import html

    v = '"A&B" <ok>'
    assert domain.render_template("{{v}}", {"v": v}) == html.escape(v, quote=True)


def attribute():
    rejects(lambda: domain.render_template("{{item.title}}", {"item": "x"}))


def index():
    rejects(lambda: domain.render_template("{{item[0]}}", {"item": "x"}))


def call():
    rejects(lambda: domain.render_template("{{item()}}", {"item": "x"}))


def control():
    rejects(lambda: domain.render_template("{% end %}", {"item": "x"}))


def undefined():
    rejects(lambda: domain.render_template("{{absent}}", {"item": "x"}))


def private():
    rejects(lambda: domain.render_template("{{_internal}}", {"item": "x"}))


def incomplete():
    rejects(lambda: domain.render_template("{{item", {"item": "x"}))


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
