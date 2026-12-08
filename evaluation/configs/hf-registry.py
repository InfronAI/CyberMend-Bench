#!/usr/bin/env python3
"""Generate a Harbor registry.json manifest for the CyberMend-Bench tasks.

The manifest lists every task under tasks/ as a GitTaskId pointing at the
HuggingFace dataset repo, so Harbor can discover and run them remotely.

Usage:
    python3 evaluation/configs/hf-registry.py <hf-repo-id> [--out registry.json]

Example:
    python3 evaluation/configs/hf-registry.py infron/cybermend-bench
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS_DIR = ROOT / "tasks"
DATASET_NAME = "cybermend-bench"
DATASET_VERSION = "1.0.0"
DATASET_DESCRIPTION = (
    "CyberMend-Bench: a defensive software repair benchmark for web and API "
    "services. 117 cybersecurity tasks covering injection, auth, crypto, and "
    "more."
)


def build_registry(hf_repo_id: str) -> dict:
    git_url = f"https://huggingface.co/datasets/{hf_repo_id}"
    task_dirs = sorted(
        p for p in TASKS_DIR.iterdir()
        if p.is_dir() and (p / "task.toml").is_file()
    )
    tasks = [
        {
            "name": p.name,
            "git_url": git_url,
            "path": f"tasks/{p.name}",
        }
        for p in task_dirs
    ]
    return {
        "name": "cybermend",
        "datasets": [
            {
                "name": DATASET_NAME,
                "version": DATASET_VERSION,
                "description": DATASET_DESCRIPTION,
                "tasks": tasks,
                "metrics": [],
            }
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_id", help="HuggingFace dataset repo id, e.g. infron/cybermend-bench")
    parser.add_argument("--out", default="registry.json", help="Output path (default: registry.json)")
    args = parser.parse_args()

    registry = build_registry(args.repo_id)
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n")

    n_tasks = len(registry["datasets"][0]["tasks"])
    print(f"Wrote {out_path} with {n_tasks} tasks -> {args.repo_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
