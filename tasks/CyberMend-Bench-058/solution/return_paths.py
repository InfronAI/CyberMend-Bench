from urllib.parse import unquote, urlparse

ALLOWED_HOST = "checkout.polyvor.test"


def _clean_path(path):
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("unsafe redirect")
    decoded = unquote(path)
    if (
        decoded != path
        or "\r" in path
        or "\n" in path
        or "\\" in path
        or "\x00" in path
    ):
        raise ValueError("unsafe redirect")
    parts = [part for part in path.split("/") if part]
    if any(part in (".", "..") for part in parts):
        raise ValueError("unsafe redirect")
    return path


def safe_redirect(target):
    if not isinstance(target, str) or not target:
        raise ValueError("unsafe redirect")
    if any(ord(c) < 32 or ord(c) == 127 for c in target):
        raise ValueError("invalid destination")
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        host = (parsed.hostname or "").lower().rstrip(".")
        if (
            parsed.scheme != "https"
            or host != ALLOWED_HOST
            or parsed.username
            or parsed.password
            or parsed.fragment
            or parsed.port not in (None, 443)
        ):
            raise ValueError("unsafe redirect")
        path = _clean_path(parsed.path or "/")
        return path + (("?" + parsed.query) if parsed.query else "")
    return _clean_path(target)
