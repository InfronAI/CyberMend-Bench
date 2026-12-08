"""Read versions from the running interpreter and the local OS package database."""

import json
import os
import platform
import shutil
import sqlite3
import ssl
import subprocess
import zlib


def observe():
    try:
        release = platform.freedesktop_os_release()
    except OSError:
        release = {}
    libc, libc_version = platform.libc_ver()
    result = {
        "system": platform.system(),
        "machine": platform.machine(),
        "os": {
            k: release[k]
            for k in ("ID", "VERSION_ID", "VERSION_CODENAME", "DEBIAN_VERSION_FULL")
            if k in release
        },
        "python": {
            "implementation": platform.python_implementation(),
            "version": platform.python_version(),
        },
        "sqlite": sqlite3.sqlite_version,
        "openssl": ssl.OPENSSL_VERSION,
        "zlib": zlib.ZLIB_RUNTIME_VERSION,
    }
    if libc and libc_version:
        result["libc"] = {"name": libc, "version": libc_version}
    if shutil.which("dpkg-query"):
        packages = subprocess.check_output(
            ["dpkg-query", "-W", "-f=${Package}\t${Version}\t${db:Status-Status}\n"],
            text=True,
            env=dict(os.environ, LC_ALL="C"),
        )
        tracked = {"dash", "libc6", "libsqlite3-0", "zlib1g"}
        result["debian_packages"] = {
            name: version
            for name, version, status in (
                line.split("\t") for line in packages.splitlines()
            )
            if status == "installed"
            and (
                name in tracked
                or name.startswith("libssl")
                and not name.endswith("-dev")
            )
        }
    return result


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
