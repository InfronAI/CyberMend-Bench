import json
import sqlite3
from pathlib import Path

import response_policy as domain


def rejects(call, *args, **kwargs):
    try:
        result = call(*args, **kwargs)
    except (ValueError, PermissionError, TypeError, SyntaxError, KeyError):
        return
    assert result is False, "expected the boundary to decline this request"


def normal():
    assert (
        domain.build_security_headers("/", "a" * 24)["X-Content-Type-Options"]
        == "nosniff"
    )


def referrer():
    assert all(
        domain.build_security_headers(p, "N" * 24)["Referrer-Policy"] == "no-referrer"
        for p in domain.ALLOWED_ROUTES
    )


def csp():
    nonce = "A" * 24
    h = domain.build_security_headers("/", nonce)["Content-Security-Policy"]
    for fragment in (
        "default-src 'none'",
        "object-src 'none'",
        "frame-ancestors 'none'",
        "base-uri 'none'",
        "script-src 'nonce-" + nonce + "'",
        "form-action 'self'",
        "connect-src https://",
    ):
        assert fragment in h
    assert "unsafe-inline" not in h


def headers():
    h = domain.build_security_headers("/", "A" * 24)
    assert (
        "includeSubDomains" in h["Strict-Transport-Security"]
        and h["Cross-Origin-Opener-Policy"] == "same-origin"
        and "camera=()" in h["Permissions-Policy"]
    )


def nonce():
    rejects(lambda: domain.build_security_headers("/", "short"))


def route():
    rejects(lambda: domain.build_security_headers("/missing", "A" * 24))


def nonce_format():
    rejects(lambda: domain.build_security_headers("/", "A" * 23 + "\nB"))


def workflow(call, route):
    a = call("POST", route, {"page": "/"})[2]
    b = call("POST", route, {"page": "/"})[2]
    assert a["Content-Security-Policy"] != b["Content-Security-Policy"]
