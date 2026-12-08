from pathlib import Path
from urllib.parse import unquote

BASE_DIR = (Path(__file__).parent / "assets").resolve()
ALLOWED_SUFFIXES = {".txt", ".json", ".md", ".png"}


def read_asset(name):
    if not isinstance(name, str) or not name or "\x00" in name:
        raise ValueError("invalid asset name")
    decoded = unquote(name)
    if decoded != name or "\\" in name:
        raise PermissionError("encoded or alternate separators are not allowed")
    requested = Path(name)
    if (
        requested.is_absolute()
        or requested.name != name
        or requested.suffix not in ALLOWED_SUFFIXES
    ):
        raise PermissionError("unsafe asset name")
    candidate = BASE_DIR / requested.name
    import os
    import stat

    fd = os.open(candidate, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise PermissionError("regular file required")
        return (
            source.read().decode("utf-8").strip()
            if requested.suffix == ".json"
            else source.read().decode("utf-8")
        )
