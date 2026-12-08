import json
import sqlite3
from pathlib import Path

import audit_event as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


MEMBER = {"tenant": "north", "role": "owner"}


def normal():
    assert domain.event(MEMBER, "approved", "round-1")["actor"] == "owner"


def reference():
    assert domain.event(MEMBER, "declined", "R-22")["reference"] == "R-22"


def decision():
    rejects(lambda: domain.event(MEMBER, "pending", "r"))


def workflow(call, route):
    code, result, _ = call(
        "POST", route, {"decision": "unknown", "reference": "example"}
    )
    assert code == 422 and result == {"error": "invalid request"}
