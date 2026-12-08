"""Validate task-level contracts and compile the reviewable service coverage index."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import tomllib

if __package__:
    from . import components
    from .business_impact import service_impact
else:
    import components
    from business_impact import service_impact

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = {"info": 0.2, "low": 0.4, "medium": 0.6, "high": 0.8, "critical": 1.0}


def release_digest(task):
    digest = hashlib.sha256()
    for path in sorted(task.rglob("*")):
        if path == task / "tests/baseline.json":
            continue
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            digest.update(path.relative_to(task).as_posix().encode() + b"\0")
            digest.update(bytes([bool(path.stat().st_mode & 0o111)]))
            digest.update(bytes.fromhex(hashlib.sha256(path.read_bytes()).hexdigest()))
    return digest.hexdigest()


def catalog(root=ROOT / "tasks"):
    result = {}
    profiles = json.loads(components.PROFILES.read_text())
    probe = components.PROBE.read_bytes()
    for task in sorted(root.glob("CyberMend-Bench-[0-9][0-9][0-9]")):
        name = task.name
        spec = tomllib.loads((task / "task.toml").read_text())
        contract = json.loads((task / "tests/contract.json").read_text())
        metadata = spec["metadata"]
        identity = spec["task"]
        authors = identity["authors"]
        if authors != [{"name": "Infron.ai"}]:
            raise ValueError(f"{name}: unexpected task authors")
        assert identity["name"] == f"infronai/{name}" and contract["task"] == name
        assert (
            contract["severity"] == metadata["severity"]
            and contract["severity"] in WEIGHTS
        )
        assert metadata["control_refs"]
        assert metadata["edition"] == contract["edition"]
        assert metadata["repair"]["weakness"] in metadata["taxonomy"]["cwe"]
        assert metadata["severity_rationale"] == contract["impact"]
        assert metadata["taxonomy"]["cwe"] and metadata["taxonomy"]["owasp_top10"]
        assert set(contract["suites"]) == {
            "unit",
            "boundary",
            "http",
            "service_boundary",
        } and all(contract["suites"].values())

        def functions(filename):
            tree = ast.parse((task / "tests" / filename).read_text())
            return {
                node.name for node in tree.body if isinstance(node, ast.FunctionDef)
            }

        suites = contract["suites"]
        business = {}
        for suite in ("unit", "http"):
            for case, title in suites[suite].items():
                key = f"{suite}.{case}"
                impact = service_impact(name, key, title)
                if not impact or impact[0] not in WEIGHTS:
                    raise ValueError(f"{name}: missing business impact for {key}: {title}")
                business[key] = {"level": impact[0], "reason": impact[1]}
        assert set(suites["boundary"]) | set(suites["unit"]) <= functions("controls.py")
        service = {
            "verify" if key == "effective" else key
            for key in suites["service_boundary"]
        }
        assert service <= functions("effective.py"), f"{name}: missing service case"
        if "protocol" in contract:
            assert set(suites["http"]) <= functions("customer_checks.py")
        inventory = components.manifest(task, profiles)
        if any((task / target).read_bytes() != probe for target in components.PROBE_COPIES):
            raise ValueError(f"{name}: runtime probe differs from the release")
        if metadata.get("component_manifest") != components.MANIFEST or inventory != json.loads((task / components.MANIFEST).read_text()):
            raise ValueError(f"{name}: component manifest differs from release inputs")
        baseline = json.loads((task / "tests/baseline.json").read_text())
        digest = release_digest(task)
        assert baseline["digest"] == digest and baseline["task"] == name
        failures = set(baseline["initial_failures"])
        declared_controls = {
            f"{suite}.{case}"
            for suite in ("boundary", "service_boundary")
            for case in suites[suite]
        }
        assert failures <= declared_controls and baseline["reference_passed"]
        assert {case.split(".", 1)[0] for case in failures} == {
            "boundary",
            "service_boundary",
        }, f"{name}: baseline must distinguish the component and the running service"
        repair_checks = set(contract["repair_checks"])
        assert repair_checks <= failures and {key.split(".", 1)[0] for key in repair_checks} == {
            "boundary", "service_boundary",
        }, f"{name}: declared repair checks must fail at both layers before the fix"
        partials = baseline.get("partial_repair_failures", {})
        if metadata["repair"]["scope"] != "family":
            assert failures - repair_checks and partials == {
                "primary_only": sorted(repair_checks),
                "security_only": sorted(failures - repair_checks),
            }, f"{name}: partial repairs must demonstrate independent failures"
        result[name] = {
            "name": identity["name"],
            "edition": metadata["edition"],
            "description": identity["description"],
            "keywords": identity["keywords"],
            "authors": [a["name"] for a in authors],
            "component_manifest": components.MANIFEST,
            "middleware_versions": {m["name"]: m["versions"] for m in inventory["middleware"]},
            "public_packages": {
                scope: {p["name"]: p["version"] for p in libraries}
                for scope, libraries in inventory["packages"].items()
            },
            "runtime_images": inventory["images"],
            "family": metadata["category"],
            "impact": contract["impact"],
            "severity": metadata["severity"],
            "severity_scheme": metadata["severity_scheme"],
            "business_impact": business,
            "repair": {**metadata["repair"], "checks": contract["repair_checks"], "partial_repair_failures": partials},
            "cvss": metadata["cvss"],
            "taxonomy": metadata["taxonomy"],
            "controls": metadata["control_refs"],
            "digest": digest,
            "initial_failures": baseline["initial_failures"],
            "checks": [
                f"{suite}.{case}"
                for suite, cases in contract["suites"].items()
                for case in cases
            ],
        }
    if not result:
        raise ValueError("no service tasks found")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "verification/service-catalog.json"
    generated = catalog()
    if args.check:
        if generated != json.loads(path.read_text()):
            raise SystemExit("service catalog differs from the published tasks")
    else:
        components.save(path, generated)
    print(
        len(generated),
        "tasks;",
        sum(len(r["checks"]) for r in generated.values()),
        "checks",
    )


if __name__ == "__main__":
    main()
