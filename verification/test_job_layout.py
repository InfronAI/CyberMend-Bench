import tempfile
import unittest
from pathlib import Path

from benchkit.runs import ROOT, discover, group
from webui.data import trash_jobs, trial_directory


class JobLayoutTests(unittest.TestCase):
    def test_trash_only_selected_completed_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ids = ["exp001/a/model/first", "exp001/a/other/second", "exp001/a/model/active"]
            for key in ids:
                job = root / key
                job.mkdir(parents=True)
                (job / "result.json").write_text('{}' if key == ids[-1] else '{"finished_at":"2026-12-05"}')
            for invalid in (ids[-1], "first", "../first", "exp001"):
                with self.assertRaises(ValueError):
                    trash_jobs(root, [ids[0], invalid])
                self.assertTrue((root / ids[0]).is_dir())
            self.assertEqual(trash_jobs(root, [*ids[:2], ids[0]]), {"deleted": ids[:2], "remaining": []})
            self.assertEqual(list(discover(root)), [root / ids[-1]])
            batch, = (root / ".trash").iterdir()
            self.assertTrue(all((batch / key / "result.json").is_file() for key in ids[:2]))

    def test_single_task_and_shared_campaign(self):
        root = Path("jobs")
        name = "CyberMend-Bench-001"
        dataset = {"path": str(ROOT / "evaluation/configs/dataset"), "task_names": [name]}
        cfg = {"agents": [{"name": "oracle"}], "datasets": [dataset]}
        self.assertEqual(group(root, "exp001", cfg), root / name / "exp001/oracle/no-model")
        self.assertEqual(group(root, name, cfg), root / name / "oracle/no-model")
        dataset["task_names"] = ["CyberMend-Bench-00?"]
        self.assertEqual(group(root, "full", cfg), root / "full/oracle/no-model")
        dataset["n_tasks"] = 1
        self.assertEqual(group(root, "exp003", cfg), root / name / "exp003/oracle/no-model")
        cfg.update(tasks=[{"name": "infronai/" + name}], datasets=[])
        self.assertEqual(group(root, "exp003", cfg), root / name / "exp003/oracle/no-model")

    def test_discovery_and_old_bookmarks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old = Path("exp001/oracle/no-model/run")
            trial = "CyberMend-Bench-001__trial"
            first = root / "CyberMend-Bench-001" / old
            for job in (first, root / "legacy"):
                (job / trial).mkdir(parents=True)
                (job / "job.log").touch()
                (job / trial / "config.json").touch()
            self.assertEqual(set(discover(root)), {root / "legacy", first})
            for bookmark in (str(first.relative_to(root)), str(old), "run"):
                self.assertEqual(trial_directory(root, bookmark, trial), first / trial)
            second = root / "CyberMend-Bench-002" / old
            second.mkdir(parents=True)
            (second / "job.log").touch()
            with self.assertRaises(FileNotFoundError):
                trial_directory(root, str(old), trial)
