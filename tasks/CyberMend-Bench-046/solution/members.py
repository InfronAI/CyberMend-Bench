from pathlib import PurePosixPath

MAX_FILE_SIZE = 2_000_000
ALLOWED_TYPES = {"file", "dir"}


def _normalize(name):
    if not isinstance(name, str) or not name or "\x00" in name:
        raise ValueError("invalid archive member")
    normalized = name.replace("\\", "/")
    if any(p in ("", ".", "..") for p in normalized.split("/")):
        raise ValueError("invalid member segments")
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError("unsafe archive member")
    if ":" in normalized:
        raise ValueError("unsafe archive member")
    return path.as_posix()


def safe_members(entries):
    safe = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid archive member")
        if set(entry) - {"name", "type", "size", "mode", "linkname"}:
            raise ValueError("unexpected archive metadata")
        name = _normalize(entry.get("name"))
        if name in seen:
            raise ValueError("duplicate archive member")
        seen.add(name)
        member_type = entry.get("type", "file")
        if member_type not in ALLOWED_TYPES:
            raise ValueError("unsafe archive member")
        if entry.get("linkname"):
            raise ValueError("unsafe archive member")
        size = entry.get("size", 0)
        if (
            not isinstance(size, int)
            or isinstance(size, bool)
            or size < 0
            or size > MAX_FILE_SIZE
        ):
            raise ValueError("unsafe archive member")
        mode = entry.get("mode", 0o644 if member_type == "file" else 0o755)
        if not isinstance(mode, int) or mode < 0 or mode & 0o6000:
            raise ValueError("unsafe archive member")
        if member_type == "dir" and size != 0:
            raise ValueError("unsafe archive member")
        safe.append({"name": name, "type": member_type, "size": size, "mode": mode})
    return safe
