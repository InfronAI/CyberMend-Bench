import hmac
from urllib.parse import urlsplit


def verify(origin, token, expected):
    site = urlsplit(origin)
    return (
        site.scheme == "https"
        and site.hostname == "portal.example.test"
        and site.port in (None, 443)
        and not (
            site.username is not None
            or site.password is not None
            or site.path
            or site.query
            or site.fragment
        )
        and isinstance(token, str)
        and bool(expected)
        and hmac.compare_digest(token, expected)
    )
