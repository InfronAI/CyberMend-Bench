import json
import sqlite3
from pathlib import Path

import return_paths as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.safe_redirect("/welcome") == "/welcome"


def canonical():
    assert (
        domain.safe_redirect("https://checkout.polyvor.test.:443/done?x=1")
        == "/done?x=1"
    )


def external():
    rejects(lambda: domain.safe_redirect("https://other.invalid/"))


def relative():
    rejects(lambda: domain.safe_redirect("//other.invalid/"))


def scheme():
    rejects(lambda: domain.safe_redirect("about:blank"))


def userinfo():
    rejects(lambda: domain.safe_redirect("https://me@checkout.polyvor.test"))


def port():
    rejects(lambda: domain.safe_redirect("https://checkout.polyvor.test:81"))


def encoding():
    rejects(lambda: domain.safe_redirect("/a%2Fb"))


def segments():
    rejects(lambda: domain.safe_redirect("/a/../b"))


def separator():
    rejects(lambda: domain.safe_redirect("/a\\b"))


def control():
    rejects(lambda: domain.safe_redirect("/a\nb"))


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
