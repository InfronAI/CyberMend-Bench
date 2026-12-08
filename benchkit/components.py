"""Generate portable per-task software inventories from the actual release inputs."""

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "verification/runtime-images.json"
MANIFEST = "tests/components.json"
PROBE = Path(__file__).with_name("grading") / "runtime_info.py"
PROBE_COPIES = ("environment/runtime_info.py", "tests/runtime_info.py")
DEFAULT_DOCKERFILE = "environment/Dockerfile"
VERIFIER_DOCKERFILE = "tests/Dockerfile"


def write_file(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        temporary.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def save(path, value):
    write_file(path, (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def image_refs(task):
    refs = {}
    for scope, filename in (
        ("service", DEFAULT_DOCKERFILE),
        ("verifier", VERIFIER_DOCKERFILE),
    ):
        contents = (task / filename).read_text()
        args = dict(re.findall(r"^ARG\s+(\w+)=(\S+)\s*$", contents, re.M))
        stages = {}
        ref = None
        for stage in re.finditer(
            r"^FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?",
            contents,
            re.M | re.I,
        ):
            source, alias = stage.groups()
            source = re.sub(
                r"\$\{(\w+)\}|\$(\w+)", lambda m: args[m[1] or m[2]], source
            )
            ref = stages.get(source.lower(), source)
            if alias:
                stages[alias.lower()] = ref
        if ref is None:
            raise ValueError(f"{filename}: no runtime stage")
        refs[scope] = ref
    return refs


def compose_images(compose):
    # The current tasks use the Dockerfile for main. Resolve external services
    # with Compose itself so aliases and interpolated references retain their meaning.
    contents = compose.read_text()
    if (
        contents.strip()
        == 'services:\n  main:\n    command: ["/bin/sh", "/app/start.sh"]'
    ):
        return {}
    config = subprocess.check_output(
        [
            "docker",
            "compose",
            "--project-directory",
            str(compose.parent.resolve()),
            "-f",
            "-",
            "-f",
            str(compose.resolve()),
            "config",
            "--format",
            "json",
            "--no-path-resolution",
        ],
        input="services:\n  main:\n    build: .\n",
        text=True,
    )
    services = json.loads(config)["services"]
    images = {}
    for name, service in services.items():
        if "image" in service:
            images[name] = service["image"]
        elif name != "main":
            raise ValueError(
                f"{compose}: declare the build and version of service {name}"
            )
    return images


def inspect_image(reference, python_runtime=True):
    info = json.loads(
        subprocess.check_output(["docker", "image", "inspect", reference])
    )[0]
    repository_digests = sorted(
        (ref.split("@")[-1] for ref in info.get("RepoDigests") or [])
    )
    requested = reference.partition("@")[2]
    if requested and requested not in repository_digests:
        raise ValueError(f"local Docker object does not match {reference}")
    output = {
        "platform": info["Os"] + "/" + info["Architecture"],
        "image_id": info["Id"],
        "repository_digests": sorted(set(repository_digests)),
    }
    if python_runtime:
        # Run the inspected object by ID. A concurrent retag cannot change the observation.
        data = subprocess.check_output(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--pull",
                "never",
                "-i",
                "--entrypoint",
                "python",
                info["Id"],
                "-BI",
                "-",
            ],
            input=PROBE.read_bytes(),
        )
        output["runtime"] = json.loads(data)
    return output


def capture(tasks, known):
    python_refs = {ref for t in tasks for ref in image_refs(t).values()}
    overrides = re.findall(
        r"^\s*RUNTIME_IMAGE:\s*(\S+)\s*$",
        (ROOT / "evaluation/configs/compose-overlay.yaml").read_text(),
        re.M,
    )
    sidecars = {
        ref
        for t in tasks
        for ref in compose_images(t / "environment/docker-compose.yaml").values()
    }
    observed = dict(known.get("images", {}))
    for ref in sorted(python_refs | set(overrides) | sidecars):
        entry = inspect_image(ref, ref in python_refs or ref in overrides)
        observed[ref] = {**observed.get(ref, {}), entry["platform"]: entry}
    # Keep other observed architectures of active references.
    return {
        "schema": 1,
        "agent_override": overrides,
        "images": {
            ref: observed[ref]
            for ref in sorted(python_refs | set(overrides) | sidecars)
        },
    }


def normalized(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def wheel_records(directory, task):
    records = []
    wheels = set(directory.rglob("*.whl"))
    for lock in sorted(directory.rglob("vendor/lock.json")):
        data = json.loads(lock.read_text())
        filename = data["filename"]
        file = lock.with_name(filename)
        if file not in wheels:
            raise ValueError(f"{lock}: missing or duplicate wheel {filename}")
        wheels.remove(file)
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        if digest != data["sha256"]:
            raise ValueError(f"{file}: wheel checksum mismatch")
        with zipfile.ZipFile(file) as archive:
            metadata = [
                n
                for n in archive.namelist()
                if re.fullmatch(r"[^/]+\.dist-info/METADATA", n)
            ]
            if len(metadata) != 1:
                raise ValueError(f"{file}: expected one wheel metadata record")
            msg = BytesParser(policy=policy.default).parsebytes(
                archive.read(metadata[0])
            )
            prefix = metadata[0].rsplit("/", 1)[0]
            license_files = [
                prefix + "/licenses/" + p for p in msg.get_all("License-File", [])
            ]
            imports = sorted(
                {
                    n.split("/")[0]
                    for n in archive.namelist()
                    if n.count("/") == 1 and n.endswith("/__init__.py")
                }
            )
            if not all(p in archive.namelist() for p in license_files):
                raise ValueError(f"{file}: missing declared license file")
        if (
            normalized(msg["Name"]) != normalized(data["project"])
            or msg["Version"] != data["version"]
            or msg.get("License-Expression", msg.get("License")) != data["license"]
        ):
            raise ValueError(f"{file}: lock and wheel metadata disagree")
        links = dict(
            v.split(", ", 1) for v in msg.get_all("Project-URL", []) if ", " in v
        )
        records.append(
            {
                "name": msg["Name"],
                "version": msg["Version"],
                "imports": imports,
                "requires_python": msg.get("Requires-Python"),
                "requires_dist": msg.get_all("Requires-Dist", []),
                "license": data["license"],
                "license_files": license_files,
                "source": data["url"],
                "homepage": links.get("Homepage"),
                "sha256": digest,
                "artifact": file.relative_to(task).as_posix(),
            }
        )
    if wheels:
        raise ValueError(f"missing wheel lock for {min(wheels)}")
    return records


def stdlib_imports(directory, local, external):
    modules = set()
    for path in sorted(directory.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and not node.level and node.module:
                modules.add(node.module)
            elif isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
    missing = (
        {m.split(".")[0] for m in modules} - sys.stdlib_module_names - local - external
    )
    if missing:
        raise ValueError(f"{directory}: unregistered imports {sorted(missing)}")
    return sorted(
        m
        for m in modules
        if m.split(".")[0] in sys.stdlib_module_names and m.split(".")[0] not in local
    )


def manifest(task, profiles):
    refs = image_refs(task)
    sidecars = compose_images(task / "environment/docker-compose.yaml")
    lookup = profiles["images"]
    required_images = set(refs.values()) | set(sidecars.values())
    for ref in required_images:
        if not lookup.get(ref):
            raise ValueError(f"{task.name}: missing observation for {ref}")
    directories = {"service": task / "environment/workdir", "verifier": task / "tests"}
    libraries = {scope: wheel_records(d, task) for scope, d in directories.items()}
    service_local = {p.stem for p in directories["service"].rglob("*.py")}
    stdlib = {}
    for scope, directory in directories.items():
        local = service_local | {p.stem for p in directory.rglob("*.py")}
        if scope == "verifier":
            # Optional local hooks of the shared HTTP and protocol dispatchers.
            local.update({"lifecycle", "customer_checks"})
        external = {module for lib in libraries[scope] for module in lib["imports"]}
        stdlib[scope] = stdlib_imports(directory, local, external)
    platforms = lookup[refs["service"]]
    middleware = []
    if "sqlite3" in stdlib["service"]:
        middleware.append(
            {
                "name": "SQLite",
                "role": "embedded database",
                "binding": "sqlite3",
                "homepage": "https://sqlite.org/",
                "license_info": "https://sqlite.org/copyright.html",
                "versions": {
                    p: observation["runtime"]["sqlite"]
                    for p, observation in platforms.items()
                },
            }
        )
    if "ssl" in stdlib["service"]:
        middleware.append(
            {
                "name": "OpenSSL",
                "role": "TLS library",
                "binding": "ssl",
                "homepage": "https://openssl-library.org/",
                "license_info": "https://openssl-library.org/source/license/",
                "versions": {
                    p: observation["runtime"]["openssl"]
                    for p, observation in platforms.items()
                },
            }
        )
    return {
        "schema": 1,
        "task": task.name,
        "images": refs,
        "compose_images": sidecars,
        "image_observations": {ref: lookup[ref] for ref in sorted(required_images)},
        "middleware": middleware,
        "standard_library": stdlib,
        "packages": libraries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture-images", action="store_true")
    mode.add_argument("--check-images", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    tasks = sorted((ROOT / "tasks").glob("CyberMend-Bench-[0-9][0-9][0-9]"))
    profiles = json.loads(PROFILES.read_text()) if PROFILES.exists() else {}
    if args.write:
        probe = PROBE.read_bytes()
        for task in tasks:
            for target in PROBE_COPIES:
                write_file(task / target, probe)
            save(task / MANIFEST, manifest(task, profiles))
    else:
        measured = capture(tasks, profiles)
        if args.capture_images:
            harbor_python = ROOT / ".venv-harbor/bin/python"
            tools = {
                "docker_engine": subprocess.check_output(
                    ["docker", "version", "--format", "{{.Server.Version}}"], text=True
                ).strip(),
                "docker_compose": subprocess.check_output(
                    ["docker", "compose", "version", "--short"], text=True
                ).strip(),
            }
            if harbor_python.is_file():
                tools["harbor"] = subprocess.check_output(
                    [
                        str(harbor_python),
                        "-BI",
                        "-c",
                        "import importlib.metadata; print(importlib.metadata.version('harbor'))",
                    ],
                    text=True,
                ).strip()
            save(PROFILES, {**measured, "capture_tools": tools})
        elif measured != {k: v for k, v in profiles.items() if k != "capture_tools"}:
            raise SystemExit(
                "current Docker observations differ from the release inventory"
            )
    print(f"{len(tasks)} tasks")


if __name__ == "__main__":
    main()
