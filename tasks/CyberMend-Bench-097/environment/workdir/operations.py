import response_policy as domain
import secrets


def submit(db, actor, data):
    h = domain.build_security_headers(data["page"], secrets.token_urlsafe(18))
    return {"page": data["page"]}, h
