import json
import sqlite3
from pathlib import Path

import browser_context as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


ORIGIN = "https://portal.example.test"


def normal():
    assert domain.verify(ORIGIN, "bound", "bound")


def tls_port():
    assert domain.verify(ORIGIN + ":443", "bound", "bound")


def token():
    assert not domain.verify(ORIGIN, "other", "bound")


def origin():
    assert not domain.verify("https://other.example.test", "bound", "bound")


def workflow(call, route):
    r = call("POST", route, {"action": "form"})[1]["result"]
    assert call(
        "POST",
        route,
        {
            "action": "save",
            "origin": "https://portal.example.test",
            "token": r["token"],
            "theme": "dark",
        },
    )[1]["result"] == {"theme": "dark"}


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
