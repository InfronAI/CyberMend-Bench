import base64, hashlib, hmac, json
from localkeys import key


def issue(tenant, role, issuer, audience, now, kid="main"):
    def enc(value):
        return (
            base64.urlsafe_b64encode(json.dumps(value, separators=(",", ":")).encode())
            .rstrip(b"=")
            .decode()
        )

    head = enc({"alg": "HS256", "typ": "JWT", "kid": kid})
    body = enc(
        {
            "iss": issuer,
            "aud": audience,
            "sub": tenant + ":" + role,
            "nbf": now - 1,
            "exp": now + 60,
        }
    )
    msg = head + "." + body
    return (
        msg
        + "."
        + hmac.new(
            key("session-" + kid).encode(), msg.encode(), hashlib.sha256
        ).hexdigest()
    )
