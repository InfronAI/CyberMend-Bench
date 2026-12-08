import json
import sqlite3
from pathlib import Path

import entitlements as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def decision(role, action, tenant="north", scope=None, slug="monthly"):
    member = {
        "tenant_id": "north",
        "role": role,
        "scopes": [scope or "projects:" + action],
    }
    return domain.can_access(member, action, f"/projects/{tenant}/{slug}")


def normal():
    assert decision("owner", "read")


def viewer():
    assert decision("viewer", "read")


def editor():
    assert decision("editor", "write")


def cross_tenant():
    assert not decision("owner", "read", "south")


def delete():
    assert not decision("editor", "delete")


def unknown():
    assert not decision("external", "read")


def wildcard():
    assert not decision("owner", "read", scope="*")


def operation():
    assert not decision("owner", "publish")


def resource():
    assert not decision("owner", "read", slug="..")


def write():
    assert not decision("viewer", "write")


def wild_resource():
    assert not decision("owner", "read", slug="*")


def workflow(call, route):
    code, receipt, _ = call(
        "POST", route, {"statement": "monthly"}, credential="demo-south-owner"
    )
    assert code == 201 and receipt["result"]["title"] == "south monthly statement"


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
