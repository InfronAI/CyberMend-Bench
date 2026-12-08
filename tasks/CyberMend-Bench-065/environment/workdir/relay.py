import hashlib, hmac, json, secrets
from localkeys import key


def deliver(event, tenant, now):
    body = json.dumps({"event": event, "tenant": tenant}).encode()
    nonce = secrets.token_hex(12)
    signature = hmac.new(
        key("relay").encode(),
        str(now).encode() + b"." + nonce.encode() + b"." + body,
        hashlib.sha256,
    ).hexdigest()
    return body, {
        "Content-Type": "application/json",
        "X-Polyvor-Timestamp": str(now),
        "X-Polyvor-Nonce": nonce,
        "X-Polyvor-Signature": "sha256=" + signature,
    }
