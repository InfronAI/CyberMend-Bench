import json
import sqlite3
from pathlib import Path

import retention as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.expired(10, 11, False)


def deadline():
    assert domain.expired(10, 10, False)


def hold():
    assert not domain.expired(10, 20, True) and not domain.expired(20, 10, False)


def cold_store():
    assert domain.expired(10, 100, False, "cold")


def workflow(call, route):
    assert call("POST", route, {"action": "sweep", "as_of": 51})[1]["result"] == {
        "removed": 1
    }
    assert call("POST", route, {"action": "sweep", "as_of": 51})[1]["result"] == {
        "removed": 0
    }
