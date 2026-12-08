import hashlib
import json
import re

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,63}$")
ALLOWED = {
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".pdf": ("application/pdf", b"%PDF-"),
    ".json": ("application/json", None),
}
MAX_SIZE = 1_000_000


def validate_upload(filename, content, content_type):
    if (
        not isinstance(filename, str)
        or not NAME_RE.fullmatch(filename)
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or "\x00" in filename
    ):
        raise ValueError("unsafe filename")
    raw = content if isinstance(content, bytes) else str(content).encode()
    if len(raw) == 0 or len(raw) > MAX_SIZE:
        raise ValueError("invalid size")
    lower = filename.lower()
    ext = "." + lower.rsplit(".", 1)[-1] if "." in lower else ""
    if any(x in {"php", "exe", "sh", "js", "html"} for x in lower.split(".")[:-1]):
        raise ValueError("invalid intermediate suffix")
    if ext not in ALLOWED:
        raise ValueError("extension not allowed")
    expected_type, magic = ALLOWED[ext]
    if content_type != expected_type:
        raise ValueError("content type mismatch")
    sample = raw[:512].lower()
    if b"<?php" in sample or b"<script" in sample or b"#!/" in sample:
        raise ValueError("active content blocked")
    if magic is not None and not raw.startswith(magic):
        raise ValueError("magic mismatch")
    if ext == ".json":
        data = json.loads(raw.decode())
        if not isinstance(data, dict) or set(data) - {"name", "kind", "version"}:
            raise ValueError("invalid json upload")
    return {
        "filename": lower,
        "content_type": expected_type,
        "size": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
