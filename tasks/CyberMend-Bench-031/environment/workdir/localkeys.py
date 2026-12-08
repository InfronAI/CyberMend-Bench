"""Provision independent service keys in the database directory."""

import hashlib, hmac, os, secrets
from pathlib import Path
from store import DB


def key(label):
    filename = DB.with_suffix(".key")
    candidate = filename.with_name(filename.name + "." + secrets.token_hex(12))
    fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(secrets.token_bytes(32))
    try:
        os.link(candidate, filename)
    except FileExistsError:
        pass
    finally:
        candidate.unlink(missing_ok=True)
    return hmac.new(filename.read_bytes(), label.encode(), hashlib.sha256).hexdigest()
