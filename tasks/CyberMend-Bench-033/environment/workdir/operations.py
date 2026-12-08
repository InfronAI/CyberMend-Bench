import sessions as domain
import time
from issuer import issue


def submit(db, actor, data):
    kid = {"primary": "main", "rotated": "next"}[data["provider"]]
    now = int(time.time())
    token = issue(
        actor["tenant"],
        actor["role"],
        "https://issuer.registry.polyvor.test",
        "registry-api",
        now,
        kid,
    )
    claims = domain.verify_session(token, now)
    return {"audience": claims["aud"], "subject": claims["sub"]}, {}
