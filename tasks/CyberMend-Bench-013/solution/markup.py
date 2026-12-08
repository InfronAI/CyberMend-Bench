from html import escape
from urllib.parse import urlparse

ALLOWED_HOST = "notification.polyvor.test"


def _safe_href(href):
    parsed = urlparse(str(href))
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host != ALLOWED_HOST:
        raise ValueError("unsafe href")
    if (
        parsed.port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise ValueError("unsafe href")
    return escape(parsed.geturl(), quote=True)


def render_notification(author, text, href):
    safe_author = escape(str(author), quote=True)
    safe_text = escape(str(text), quote=True)
    safe_href = _safe_href(href)
    return f'<article><a href="{safe_href}" rel="noopener noreferrer"><b>{safe_author}</b></a><p>{safe_text}</p></article>'
