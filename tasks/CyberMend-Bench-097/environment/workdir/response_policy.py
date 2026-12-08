import re

NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
ALLOWED_ROUTES = {"/", "/dashboard", "/settings", "/health"}


def build_security_headers(route, nonce):
    if route not in ALLOWED_ROUTES:
        raise ValueError("unknown route")
    if not isinstance(nonce, str) or not NONCE_RE.fullmatch(nonce):
        raise ValueError("invalid nonce")
    csp = "; ".join(
        [
            "default-src 'none'",
            "base-uri 'none'",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "img-src 'self' data:",
            "style-src 'self'",
            "script-src 'nonce-" + nonce + "'",
            "connect-src https://admin.polyvor.test",
            "form-action 'self'",
        ]
    )
    return {
        "Content-Security-Policy": csp,
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer" if route == "/" else "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Cross-Origin-Opener-Policy": "same-origin",
    }
