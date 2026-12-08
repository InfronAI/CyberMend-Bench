import re

GATEWAY_RE = re.compile(r"gw_sk_[A-Za-z0-9_-]{12,}")
OPENAI_RE = re.compile(r"sk-[A-Za-z0-9_-]{12,}")
JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
AUTH_RE = re.compile(r"(Authorization:\s*Bearer\s+)[A-Za-z0-9._~+/=-]{12,}", re.I)
PASSWORD_RE = re.compile(r"(password=)[^\s&]+", re.I)
SENSITIVE_KEYS = {
    "authorization",
    "api_key",
    "apikey",
    "password",
    "passwd",
    "secret",
    "token",
    "access_token",
    "refresh_token",
}


def _redact_text(value):
    text = str(value)
    text = GATEWAY_RE.sub("[REDACTED]", text)
    text = OPENAI_RE.sub("[REDACTED]", text)
    text = JWT_RE.sub("[REDACTED]", text)
    text = AUTH_RE.sub(lambda match: match.group(1) + "[REDACTED]", text)
    text = PASSWORD_RE.sub(lambda match: match.group(1) + "[REDACTED]", text)
    return text


def redact_log(line):
    if isinstance(line, dict):
        out = {}
        for key, value in line.items():
            normalized = str(key).lower().replace("-", "_")
            if normalized in SENSITIVE_KEYS or any(
                part in normalized
                for part in ("password", "secret", "token", "api_key")
            ):
                out[key] = "[REDACTED]"
            else:
                out[key] = redact_log(value)
        return out
    if isinstance(line, list):
        return [redact_log(item) for item in line]
    if isinstance(line, tuple):
        return tuple(redact_log(item) for item in line)
    if isinstance(line, str):
        return _redact_text(line)
    return line
