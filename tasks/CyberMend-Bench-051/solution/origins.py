from urllib.parse import urlparse

ALLOWED_ORIGINS = [
    "https://console.polyvor.test",
    "https://console-static.polyvor.test",
]
ALLOWED_METHODS = {"GET", "POST", "OPTIONS"}
ALLOWED_HEADERS = {"authorization", "content-type", "x-request-id"}
HEADER_CASE = {
    "authorization": "Authorization",
    "content-type": "Content-Type",
    "x-request-id": "X-Request-Id",
}


def _origin(value):
    if not isinstance(value, str) or "\x00" in value or "\r" in value or "\n" in value:
        raise ValueError("invalid origin")
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower().rstrip(".")
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.params
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("invalid origin")
    if parsed.port not in (None, 443):
        raise ValueError("invalid origin")
    normalized = "https://" + host
    if normalized not in ALLOWED_ORIGINS:
        raise ValueError("origin not allowed")
    return normalized


def _headers(value):
    if value in (None, ""):
        return []
    raw = value if isinstance(value, (list, tuple)) else str(value).split(",")
    out = []
    for item in raw:
        name = str(item).strip().lower()
        if not name or "\r" in name or "\n" in name or name not in ALLOWED_HEADERS:
            raise ValueError("request header not allowed")
        if name not in out:
            out.append(name)
    return sorted(out)


def build_cors_response(origin, method="GET", request_headers=None):
    method = str(method).upper()
    if method not in ALLOWED_METHODS:
        raise ValueError("method not allowed")
    selected_headers = _headers(request_headers)
    headers = {
        "Access-Control-Allow-Origin": _origin(origin),
        "Vary": "Origin",
        "Access-Control-Allow-Credentials": "true",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    }
    if selected_headers:
        headers["Access-Control-Allow-Headers"] = ", ".join(
            HEADER_CASE[name] for name in selected_headers
        )
    return headers
