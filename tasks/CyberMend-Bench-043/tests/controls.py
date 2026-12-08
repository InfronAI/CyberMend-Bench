import json
import sqlite3
from pathlib import Path

import journal as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert domain.redact_log({"code": 200, "message": "ready"}) == {
        "code": 200,
        "message": "ready",
    }


def metadata():
    assert domain.redact_log([{"api-key": "synthetic-value"}]) == [
        {"api-key": "[REDACTED]"}
    ]


def structured():
    result = domain.redact_log(
        {"detail": [{"refresh_token": "private", "step": 3}, {"password": "value"}]}
    )
    assert result == {
        "detail": [
            {"refresh_token": "[REDACTED]", "step": 3},
            {"password": "[REDACTED]"},
        ]
    }


def bearer():
    assert "[REDACTED]" in domain.redact_log("Authorization: Bearer abcdefghijklmnop")


def assignment():
    assert "[REDACTED]" in domain.redact_log("password=example-value")


def gateway():
    assert "[REDACTED]" in domain.redact_log("gw_sk_abcdefghijklmn")


def token():
    assert "[REDACTED]" in domain.redact_log("sk-abcdefghijklmn")


def jwt():
    assert "[REDACTED]" in domain.redact_log("eyJabcdefgh.abcdefghij.abcdefghij")


def bearer_format():
    assert (
        domain.redact_log("Authorization: Bearer abcdefghijklmnop")
        == "Authorization: Bearer [REDACTED]"
    )
