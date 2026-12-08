"""Locate Harbor runs and launch a single-agent config in its results group."""
import argparse
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote, unquote
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "tasks"
EVALUATION = ROOT / "evaluation"
CONFIGS = EVALUATION / "configs"
JOBS = EVALUATION / "jobs"
BENCH_TASK = re.compile(r"CyberMend-Bench-[0-9]{3}")


def component(label):
    if not isinstance(label, str) or not label.strip():
        raise ValueError("Experiment, agent, and model names must be nonempty")
    encoded = quote(label, safe="[]").replace("~", "%7E")
    if encoded.startswith(".") or encoded in {"unspecified", "no-model"}:
        encoded = f"%{ord(encoded[0]):02X}" + encoded[1:]
    if label != label.lower() or len(encoded) > 220:
        encoded = encoded[:220] + "~" + sha256(label.encode()).hexdigest()[:16]
    return encoded


def single_bench_task(config):
    """Return the task identified by all selectors, when the configuration names one."""
    names = set()
    for task in config.get("tasks") or []:
        names.add(Path(task.get("path") or task.get("name") or "").name)
    for dataset in config.get("datasets") or []:
        patterns = dataset.get("task_names") or []
        if dataset.get("path") and Path(dataset["path"]).resolve() == TASKS:
            available = sorted(p.parent.name for p in TASKS.glob("*/task.toml"))
            excluded = dataset.get("exclude_task_names") or []
            selected = [name for name in available
                        if (not patterns or any(fnmatchcase(name, pattern) for pattern in patterns))
                        and not any(fnmatchcase(name, pattern) for pattern in excluded)]
            selected = selected[:dataset.get("n_tasks")]
        else:
            if not patterns:
                return None
            selected = patterns
        names.update(Path(name).name for name in selected)
    if len(names) == 1:
        name = names.pop()
        if BENCH_TASK.fullmatch(name):
            return name
    return None


def group(root, experiment, config):
    agents = config.get("agents") or []
    if len(agents) != 1:
        raise ValueError("Grouping runs by agent and model requires exactly one agent in each configuration")
    agent = agents[0].get("name") or agents[0].get("import_path")
    model = agents[0].get("model_name")
    model_dir = component(model) if model else ("no-model" if agent in {"nop", "oracle"} else "unspecified")
    task = single_bench_task(config)
    parent = root / (experiment if BENCH_TASK.fullmatch(experiment) else component(experiment))
    if task and task != experiment:
        parent = root / task / component(experiment)
    return parent / component(agent) / model_dir


def is_job(path):
    return any((path / name).is_file() for name in ("config.json", "result.json", "job.log"))


def discover(root):
    """Find runs below task or experiment groups and stop before trial artifacts."""
    def walk(parent, depth):
        for path in sorted(parent.iterdir()):
            if parent == root and path.name == ".trash":
                continue
            if path.is_symlink() or not path.is_dir():
                continue
            if is_job(path):
                yield path
            elif depth < 5:
                yield from walk(path, depth + 1)
    yield from walk(root, 1)


def job_aliases(relative):
    aliases = [relative.name]
    if len(relative.parts) == 5 and BENCH_TASK.fullmatch(relative.parts[0]):
        aliases.append(Path(*relative.parts[1:]).as_posix())
    return aliases


def display_label(directory):
    return unquote(directory.partition("~")[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", help="Task or experiment name, such as CyberMend-Bench-001, exp003, or full")
    parser.add_argument("config", type=Path, help="Harbor JSON configuration for one agent")
    parser.add_argument("--dry-run", action="store_true", help="Print the destination for the new run")
    args = parser.parse_args()
    try:
        cfg = json.loads(args.config.read_text())
        # Repository presets resolve from the project root even when launched elsewhere.
        base = ROOT if args.config.resolve().is_relative_to(CONFIGS) else Path.cwd()
        for dataset in cfg.get("datasets") or []:
            if dataset.get("path"):
                dataset["path"] = str((base / dataset["path"]).resolve())
        parent = group(JOBS, args.experiment, cfg)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    run = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ") + "__" + uuid4().hex[:12]
    print(parent / run, flush=True)
    if not args.dry_run:
        venv_bin = ROOT / ".venv-harbor/bin"
        environment = cfg.get("environment") or {}
        if environment.get("extra_docker_compose"):
            environment["extra_docker_compose"] = [str((base / path).resolve()) for path in environment["extra_docker_compose"]]
        # Service tasks declare their own before/after artifacts. For other
        # checkouts keep the original workspace-diff support of this launcher.
        datasets = cfg.get("datasets") or []
        local_services = bool(datasets) and not cfg.get("tasks")
        for dataset in datasets:
            directory = Path(dataset["path"]) if dataset.get("path") else None
            tasks = list(directory.glob("*/task.toml")) if directory else []
            if not tasks or any(not (task.parent / "tests/baseline.json").is_file() for task in tasks):
                local_services = False
                break
        if not local_services and environment.get("type", "docker") == "docker" and not environment.get("import_path"):
            environment = cfg.setdefault("environment", environment)
            overlays = environment.setdefault("extra_docker_compose", [])
            capture = str(CONFIGS / "patch-compose.yaml")
            if capture not in overlays:
                overlays.append(capture)
            artifacts = cfg.setdefault("artifacts", [])
            for source, target in (("/tmp/harbor-patch-base", "patch/before"), ("/app", "patch/after")):
                if not any(isinstance(a, dict) and a.get("destination") == target for a in artifacts):
                    artifacts.append({"source": source, "destination": target,
                                      "exclude": [".git", "__pycache__", "*.pyc", ".pytest_cache"]})
        with tempfile.TemporaryDirectory() as temporary:
            resolved = Path(temporary) / "run.json"
            resolved.write_text(json.dumps(cfg))
            command = [str(venv_bin / "python"), str(venv_bin / "harbor"), "run", "--config", str(resolved), "--jobs-dir", str(parent), "--job-name", run]
            raise SystemExit(subprocess.run(command).returncode)


if __name__ == "__main__":
    main()
