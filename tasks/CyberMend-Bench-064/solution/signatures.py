import hashlib
import hmac
import json
import re
from localkeys import key

SECRET = key("relay")
NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{12,64}$")


def verify_webhook(body, headers, now=1700000000):
    if not isinstance(headers, dict):
        raise ValueError("headers required")
    normalized = {str(k).lower(): str(v) for k, v in headers.items()}
    if normalized.get("content-type") != "application/json":
        raise ValueError("invalid content type")
    try:
        ts = int(normalized["x-polyvor-timestamp"])
        nonce = normalized["x-polyvor-nonce"]
        signature = normalized["x-polyvor-signature"]
    except (KeyError, ValueError) as exc:
        raise ValueError("missing signature metadata") from exc
    if abs(int(now) - ts) > 300 or not NONCE_RE.fullmatch(nonce):
        raise ValueError("stale or invalid webhook")
    raw = body if isinstance(body, bytes) else str(body).encode()
    signed = str(ts).encode() + b"." + nonce.encode() + b"." + raw
    expected = "sha256=" + hmac.new(SECRET.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("bad signature")
    data = json.loads(raw.decode())
    if not isinstance(data, dict) or not isinstance(data.get("event"), str):
        raise ValueError("invalid payload")
    return data
