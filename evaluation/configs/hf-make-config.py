#!/usr/bin/env python3
"""Convert a local Harbor run config to pull tasks from a HuggingFace dataset.

Replaces the dataset ``"path": "tasks"`` entry with a ``"repo"`` entry that
points at a HuggingFace dataset repo, keeping everything else (agents,
environment, overlays) unchanged.

Usage:
    python3 evaluation/configs/hf-make-config.py <input.json> <output.json> \
        [--repo infron/cybermend-bench]

Example:
    python3 evaluation/configs/hf-make-config.py \
        evaluation/configs/full-run.json \
        evaluation/configs/full-run-hf.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_REPO = "infron/cybermend-bench"


def to_hf_config(cfg: dict, repo_id: str) -> dict:
    git_url = f"https://huggingface.co/datasets/{repo_id}"
    for ds in cfg.get("datasets", []):
        # Only convert local tasks/ datasets; leave registry / package refs alone.
        if ds.get("path") == "tasks" and not ds.get("repo"):
            ds.pop("path", None)
            ds["repo"] = git_url
            ds["path"] = "tasks"  # repo-relative path inside the HF repo
    return cfg


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Input local config JSON")
    parser.add_argument("output", help="Output HF config JSON")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"HF dataset repo id (default: {DEFAULT_REPO})")
    args = parser.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)
    cfg = json.loads(in_path.read_text())
    cfg = to_hf_config(cfg, args.repo)
    out_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")

    n_ds = len(cfg.get("datasets", []))
    print(f"Wrote {out_path} ({n_ds} dataset(s) -> {args.repo})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
