"""Published task specifications, independent of the jobs directory."""
import json
import tomllib
from pathlib import Path

from benchkit.runs import BENCH_TASK, ROOT, TASKS


def releases():
    return json.loads((ROOT / "verification/service-catalog.json").read_text(encoding="utf-8"))


def title(directory):
    with (directory / "environment/workdir/README.md").open(encoding="utf-8") as stream:
        return stream.readline().removeprefix("# ").strip()


def task_index():
    return [
        {"id": key, "title": title(TASKS / key), "checks": len(row["checks"]),
         **{k: row[k] for k in ("family", "severity", "keywords", "edition")},
         "cwe": row["taxonomy"]["cwe"]}
        for key, row in sorted(releases().items()) if BENCH_TASK.fullmatch(key)
    ]


def task_spec(key):
    if not BENCH_TASK.fullmatch(key) or not (row := releases().get(key)):
        raise FileNotFoundError
    directory = TASKS / key
    with (directory / "task.toml").open("rb") as stream:
        spec = tomllib.load(stream)
    contract = json.loads((directory / "tests/contract.json").read_text())
    components = json.loads((directory / "tests/components.json").read_text())
    return {
        "id": key, "title": title(directory),
        **{k: row[k] for k in ("name", "edition", "authors", "description", "keywords", "family",
                               "severity", "severity_scheme", "impact", "controls", "cvss", "taxonomy",
                               "digest", "business_impact", "middleware_versions", "public_packages", "runtime_images")},
        "schema": spec["schema_version"], "agent": spec["agent"], "environment": spec["environment"],
        "verifier": spec["verifier"], "route": contract["route"], "protocol": contract.get("protocol", "http"),
        "suite_counts": {suite: len(cases) for suite, cases in contract["suites"].items()},
        "runtime": {image: {platform: observation["runtime"] for platform, observation in profiles.items()}
                    for image, profiles in components["image_observations"].items()},
        "stdlib": components["standard_library"],
    }
