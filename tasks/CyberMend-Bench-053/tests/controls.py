import json
import sqlite3
from pathlib import Path

import origins as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert (
        domain.build_cors_response("https://billing.polyvor.test")["Vary"] == "Origin"
    )


def canonical():
    assert (
        domain.build_cors_response("HTTPS://BILLING.POLYVOR.TEST.:443")[
            "Access-Control-Allow-Origin"
        ]
        == "https://billing.polyvor.test"
    )


def headers():
    h = domain.build_cors_response(
        "https://billing.polyvor.test", "POST", ["authorization", "content-type"]
    )
    assert (
        h["Access-Control-Allow-Headers"] == "Authorization, Content-Type"
        and h["Access-Control-Allow-Credentials"] == "true"
    )


def origin():
    rejects(lambda: domain.build_cors_response(*["https://other.invalid"]))


def transport():
    rejects(lambda: domain.build_cors_response(*["http://billing.polyvor.test"]))


def userinfo():
    rejects(lambda: domain.build_cors_response(*["https://me@billing.polyvor.test"]))


def path():
    rejects(lambda: domain.build_cors_response(*["https://billing.polyvor.test/a"]))


def method():
    rejects(
        lambda: domain.build_cors_response(*["https://billing.polyvor.test", "TRACE"])
    )


def field():
    rejects(
        lambda: domain.build_cors_response(
            *["https://billing.polyvor.test", "POST", ["unknown"]]
        )
    )


def control():
    rejects(lambda: domain.build_cors_response(domain.ALLOWED_ORIGINS[0] + "\n"))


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
