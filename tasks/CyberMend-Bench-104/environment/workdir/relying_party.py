def eligible(claims, issuer, client, nonce):
    audiences = claims.get("aud")
    if isinstance(audiences, str):
        audiences = [audiences]
    if not isinstance(audiences, list) or not all(
        isinstance(v, str) for v in audiences
    ):
        return False
    return (
        claims.get("iss") == issuer
        and bool(claims.get("sub"))
        and audiences == [client]
        and claims.get("nonce") == nonce
        and (len(audiences) == 1 or claims.get("azp") == client)
    )
