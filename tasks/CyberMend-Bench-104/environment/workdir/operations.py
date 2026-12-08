import relying_party as domain
import secrets


def submit(db, actor, data):
    partner = data["partner"]
    client = {
        "directory": "directory-ui",
        "reports": "reports-ui",
        "reports-suite": "reports-ui",
    }[partner]
    issuer = "https://id.partner.test"
    nonce = secrets.token_urlsafe(16)
    claims = {"iss": issuer, "sub": actor["credential"], "aud": client, "nonce": nonce}
    if partner == "reports-suite":
        claims.update(aud=["reports-api", client], azp=client)
    if not domain.eligible(claims, issuer, client, nonce):
        raise PermissionError
    db.execute(
        "INSERT INTO events VALUES (?,?,?)", (actor["tenant"], "consent", client)
    )
    return {"client": client, "enrolled": True}, {}
