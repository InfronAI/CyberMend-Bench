import re

SAFE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
SAFE_SOURCES = {"dist": "dist", "release": "release", "public": "public"}
COMPRESSIONS = {"gz": "-czf", "xz": "-cJf"}


def build_backup_args(project, source="dist", compression="gz"):
    if not isinstance(project, str) or not SAFE.fullmatch(project):
        raise ValueError("unsafe project name")
    if source not in SAFE_SOURCES:
        raise ValueError("unsafe source")
    if compression not in COMPRESSIONS:
        raise ValueError("unsafe compression")
    suffix = "tgz" if compression == "gz" else "txz"
    return {
        "argv": [
            "tar",
            COMPRESSIONS[compression],
            f"/tmp/{project}.{suffix}",
            SAFE_SOURCES[source],
        ],
        "cwd": f"/srv/projects/{project}",
        "env": {
            "PATH": "/usr/bin:/bin",
            "LANG": "C" if compression == "xz" else "C.UTF-8",
        },
        "shell": False,
    }
