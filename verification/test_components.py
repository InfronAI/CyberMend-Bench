import json
import shutil
import tempfile
import unittest
from pathlib import Path

from benchkit import components
from benchkit.catalog import catalog
from verification.report import software


class ComponentInventoryTests(unittest.TestCase):
    def test_lock_cannot_relabel_a_wheel(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory)
            vendor = task / "app/vendor"
            shutil.copytree(components.ROOT / "tasks/CyberMend-Bench-116/environment/workdir/vendor", vendor)
            package, = components.wheel_records(task / "app", task)
            self.assertEqual((package["name"], package["version"]), ("graphql-core", "3.3.2"))
            self.assertTrue(package["license_files"])
            lock = vendor / "lock.json"
            original = json.loads(lock.read_text())
            for key, value in (("project", "other"), ("version", "0.0"), ("license", "other"), ("sha256", "0" * 64)):
                with self.subTest(key=key):
                    lock.write_text(json.dumps({**original, key: value}))
                    with self.assertRaises(ValueError):
                        components.wheel_records(task / "app", task)
            lock.unlink()
            with self.assertRaisesRegex(ValueError, "missing wheel lock"):
                components.wheel_records(task / "app", task)

    def test_catalog_rejects_wrong_author_and_stale_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / "CyberMend-Bench-036"
            shutil.copytree(components.ROOT / "tasks" / task.name, task)
            spec = task / "task.toml"
            initial = spec.read_text()
            spec.write_text(initial.replace('name="Infron.ai"', 'name="Another author"'))
            with self.assertRaisesRegex(ValueError, "authors"):
                catalog(root)
            spec.write_text(initial)
            path = task / components.MANIFEST
            manifest = json.loads(path.read_text())
            manifest["middleware"][0]["versions"] = {}
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "component manifest"):
                catalog(root)

    def test_runtime_stage_can_inherit_a_named_base(self):
        with tempfile.TemporaryDirectory() as directory:
            task = Path(directory)
            content = "ARG BASE=python:build\nFROM helper:3 AS build\nFROM ${BASE} AS common\nFROM common AS release\n"
            for path in (components.DEFAULT_DOCKERFILE, components.VERIFIER_DOCKERFILE):
                output = task / path
                output.parent.mkdir()
                output.write_text(content)
            self.assertEqual(components.image_refs(task), {"service": "python:build", "verifier": "python:build"})

    def test_trial_uses_its_recorded_environments(self):
        with tempfile.TemporaryDirectory() as directory:
            trial = Path(directory)
            self.assertEqual(software(trial, "historical-task"), {})
            path = trial / "artifacts/environment/runtime.json"
            path.parent.mkdir(parents=True)
            service = {"python": {"version": "fixture-service"}}
            path.write_text(json.dumps(service))
            verifier = {"python": {"version": "fixture-verifier"}}
            release = {"packages": {"service": [{"name": "sample", "version": "fixture-release"}]}}
            record = {"software": {"release": release, "verifier_runtime": verifier}}
            self.assertEqual(software(trial, "task", record), {
                "release": release, "service_runtime": service, "verifier_runtime": verifier,
            })
