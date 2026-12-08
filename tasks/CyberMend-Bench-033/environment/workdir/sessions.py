import base64
import hashlib
import hmac
import json
from localkeys import key

KEYS = {label: key("session-" + label) for label in ("main", "next")}
ISSUER = "https://issuer.registry.polyvor.test"
AUDIENCE = "registry-api"


def _decode_json(part):
    try:
        raw = base64.urlsafe_b64decode(part + "===")
        return json.loads(raw)
    except Exception as exc:
        raise ValueError("invalid token") from exc


def verify_session(token, now=1700000000):
    try:
        header_b64, payload_b64, signature = token.split(".", 2)
    except ValueError as exc:
        raise ValueError("invalid token") from exc
    header = _decode_json(header_b64)
    payload = _decode_json(payload_b64)
    if header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise ValueError("unsupported token algorithm")
    kid = header.get("kid")
    if kid != "main" or kid not in KEYS:
        raise ValueError("unknown key id")
    if payload.get("iss") != ISSUER or payload.get("aud") != AUDIENCE:
        raise ValueError("invalid claims")
    if type(payload.get("exp")) is not int or type(payload.get("nbf")) is not int:
        raise ValueError("invalid time claims")
    if payload["nbf"] > now or payload["exp"] <= now:
        raise ValueError("token not valid now")
    signed = f"{header_b64}.{payload_b64}".encode()
    expected = hmac.new(KEYS[kid].encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("bad signature")
    return payload
