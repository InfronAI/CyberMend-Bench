"""Compare collected workspaces, or confirmed writes from an archived Claude log."""
import difflib
import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# Keep large/binary changes in the file list without rendering their contents.
MAX_TEXT = 512 * 1024
MAX_PREVIEW_LINES = 3000
HUNK = re.compile(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass(frozen=True)
class Entry:
    mode: str
    digest: str
    text: str | None


def text_entry(value):
    return Entry("100644", hashlib.sha256(value.encode()).hexdigest(), value)


def tree(root):
    entries = {}
    def scan(directory):
        for path in directory.iterdir():
            mode = path.lstat().st_mode
            name = path.relative_to(root).as_posix()
            if stat.S_ISLNK(mode):
                target = os.fsencode(os.readlink(path))
                entries[name] = Entry("120000", hashlib.sha256(target).hexdigest(), os.fsdecode(target))
            elif stat.S_ISDIR(mode):
                scan(path)
            elif stat.S_ISREG(mode):
                with path.open("rb") as stream:
                    if path.stat().st_size > MAX_TEXT:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                        text = None
                    else:
                        data = stream.read()
                        digest = hashlib.sha256(data).hexdigest()
                        try:
                            text = data.decode() if b"\0" not in data else None
                        except UnicodeDecodeError:
                            text = None
                entries[name] = Entry("100755" if mode & 0o111 else "100644", digest, text)
            else:
                raise ValueError("The snapshot contains a special file")
    scan(root)
    return entries


def snapshots(trial):
    manifest = trial / "artifacts/manifest.json"
    if manifest.resolve() != manifest or not manifest.is_file():
        return None
    entries = json.loads(manifest.read_text())
    expected = {("artifacts/patch/before", "/tmp/harbor-patch-base"),
                ("artifacts/patch/after", "/app")}
    found = {(e.get("destination"), e.get("source")) for e in entries
             if e.get("status") == "ok" and e.get("type") == "directory"}
    if not expected.issubset(found):
        return None
    roots = [trial / "artifacts/patch" / side for side in ("before", "after")]
    if any(p.resolve() != p or not p.is_dir() for p in roots):
        raise ValueError("The snapshot directory is missing")
    return tree(roots[0]), tree(roots[1])


def recorded_writes(trial):
    log = trial / "agent/claude-code.txt"
    before, after = {}, {}
    if log.resolve() != log or not log.is_file():
        return before, after
    seen = set()
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get("type") != "user":
                continue
            result = event.get("tool_use_result")
            if not isinstance(result, dict) or "structuredPatch" not in result:
                continue
            path = PurePosixPath(result.get("filePath") or ".")
            if not path.is_relative_to("/app") or ".." in path.parts or path == PurePosixPath("/app"):
                continue
            old = result.get("originalFile")
            if old is not None and not isinstance(old, str):
                continue
            if isinstance(result.get("content"), str):
                new = result["content"]
            elif isinstance(old, str) and isinstance(result.get("oldString"), str) and isinstance(result.get("newString"), str):
                search = result["oldString"]
                if not search or search not in old:
                    continue
                new = old.replace(search, result["newString"], -1 if result.get("replaceAll") else 1)
            else:
                continue
            name = path.relative_to("/app").as_posix()
            if name not in seen and old is not None:
                before[name] = text_entry(old)
            seen.add(name)
            after[name] = text_entry(new)
    return before, after


def changed_file(name, left, right, budget):
    status = "added" if left is None else "deleted" if right is None else "modified"
    result = {"name": name, "status": status, "added": 0, "deleted": 0, "hunks": [], "note": ""}
    if left and right and left.mode != right.mode:
        result["note"] = f"File mode {left.mode} → {right.mode}"
    if any(e and e.text is None for e in (left, right)):
        result.update(added=None, deleted=None, note="Text diff omitted for a binary or large file.")
        return result, budget
    old = left.text if left else ""
    new = right.text if right else ""
    diff = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                fromfile="before", tofile="after", lineterm="")
    next(diff, None)
    next(diff, None)
    hunk = None
    for line in diff:
        match = HUNK.match(line)
        if match:
            old_no, new_no = map(int, match.groups())
            hunk = {"header": line, "lines": []}
            if budget > 0:
                result["hunks"].append(hunk)
            continue
        sign = line[0]
        if sign == "+":
            result["added"] += 1
        elif sign == "-":
            result["deleted"] += 1
        if budget > 0:
            hunk["lines"].append([sign, old_no if sign != "+" else None, new_no if sign != "-" else None,
                                  line[1:].removesuffix("\n"), not line.endswith("\n")])
            budget -= 1
        else:
            result["truncated"] = True
        old_no += sign != "+"
        new_no += sign != "-"
    return result, budget


def patch(trial):
    trial = trial.absolute()
    try:
        pair = snapshots(trial)
        if pair is None:
            before, after = recorded_writes(trial)
            source = "writes" if before or after else "unavailable"
        else:
            before, after = pair
            source = "snapshot"
        files = []
        budget = MAX_PREVIEW_LINES
        for name in sorted(before.keys() | after.keys()):
            left, right = before.get(name), after.get(name)
            if left != right:
                change, budget = changed_file(name, left, right, budget)
                files.append(change)
        return {"source": source, "files": files}
    except (OSError, ValueError, RecursionError):
        return {"source": "unavailable", "files": [], "notice": "The complete diff could not be read for this trial."}
