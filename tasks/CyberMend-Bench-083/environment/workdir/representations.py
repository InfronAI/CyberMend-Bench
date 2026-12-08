from urllib.parse import parse_qsl, quote, urlsplit
import hashlib
import re

ALLOWED_METHODS = {"GET", "HEAD"}
ALLOWED_HOST = "profile.polyvor.test"
VARY_HEADERS = {"accept-language"}


def _header(headers, name):
    values = []
    for key, value in (headers or {}).items():
        if (
            "\r" in str(key)
            or "\n" in str(key)
            or "\r" in str(value)
            or "\n" in str(value)
        ):
            raise ValueError("header injection")
        if str(key).lower() == name:
            values.append(str(value).strip().lower())
    if len(values) > 1:
        raise ValueError("duplicate header")
    return values[0] if values else ""


def cache_key(method, path, headers, body=""):
    method = str(method).upper()
    if method not in ALLOWED_METHODS:
        raise ValueError("uncacheable method")
    for key in headers or {}:
        if str(key).lower() in {"x-forwarded-host", "forwarded", "x-original-host"}:
            raise ValueError("host override header blocked")
    host = _header(headers, "host").rstrip(".")
    if host != ALLOWED_HOST:
        raise ValueError("unexpected host")
    split = urlsplit(path)
    if split.scheme or split.netloc or split.fragment or "\\" in path or "\x00" in path:
        raise ValueError("unsafe path")
    parts = [quote(part, safe="") for part in split.path.split("/") if part]
    if not parts or any(part in (".", "..") for part in split.path.split("/")):
        raise ValueError("unsafe path")
    seen = set()
    query = []
    for key, value in parse_qsl(
        split.query, keep_blank_values=True, strict_parsing=False
    ):
        if key in seen or key.lower() in {"utm_source", "utm_campaign"}:
            continue
        if (
            not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", key)
            or "\r" in value
            or "\n" in value
        ):
            raise ValueError("unsafe query")
        seen.add(key)
        query.append((key, value))
    query.sort(key=lambda pair: 0)
    vary = []
    for name in sorted(VARY_HEADERS):
        value = _header(headers, name)
        if value:
            vary.append(name + "=" + value)
    body_hash = (
        hashlib.sha256(
            (body if isinstance(body, bytes) else str(body).encode())
        ).hexdigest()[:16]
        if method == "HEAD"
        else ""
    )
    return "|".join(
        [
            method,
            host,
            "/" + "/".join(parts),
            "&".join(f"{k}={v}" for k, v in query),
            ";".join(vary),
            body_hash,
        ]
    )
