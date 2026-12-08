import json
import sqlite3
from pathlib import Path

import representations as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def key(path, lang="en", **headers):
    return domain.cache_key(
        "GET",
        path,
        {"host": "catalog.polyvor.test", "accept-language": lang, **headers},
    )


def normal():
    assert "catalog.polyvor.test" in key("/catalog")


def equivalence():
    assert key("/catalog?b=2&a=1") == key("/catalog?a=1&b=2")


def vary():
    assert key("/catalog", "en") != key("/catalog", "fr") and key("/catalog") == key(
        "/catalog?utm_source=example"
    )


def absolute():
    rejects(lambda: key("https://other.invalid/a"))


def fragment():
    rejects(lambda: key("/a#b"))


def segments():
    rejects(lambda: key("/a/../b"))


def separator():
    rejects(lambda: key("/a\\b"))


def override():
    rejects(lambda: key("/catalog", **{"x-forwarded-host": "elsewhere.invalid"}))


def method():
    rejects(
        lambda: domain.cache_key("POST", "/catalog", {"host": "catalog.polyvor.test"})
    )


def linebreak():
    rejects(lambda: key("/catalog", **{"host": "bad\nvalue"}))


def duplicate_host():
    rejects(lambda: key("/catalog", **{"Host": "second.invalid"}))


def workflow(call, route):
    code, r, _ = call("POST", route, {"path": "/catalog", "language": "en"})
    assert code == 201 and r["result"]["cached"] is True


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
