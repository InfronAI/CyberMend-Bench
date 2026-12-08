#!/usr/bin/env bash
# Upload CyberMend-Bench tasks to a HuggingFace dataset repository.
#
# Prerequisites:
#   1. Install harbor venv:  python3 -m venv .venv-harbor && .venv-harbor/bin/pip install harbor
#   2. Log in to HF Hub:     .venv-harbor/bin/hf login
#   3. Create the dataset repo on huggingface.co (or pass --create-repo)
#
# Usage:
#   bash evaluation/configs/hf-upload.sh <hf-repo-id> [--create-repo]
#
# Example:
#   bash evaluation/configs/hf-upload.sh infron/cybermend-bench --create-repo
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

REPO_ID="${1:-}"
CREATE_REPO="${2:-}"

if [[ -z "$REPO_ID" ]]; then
  echo "Usage: $0 <hf-repo-id> [--create-repo]" >&2
  echo "Example: $0 infron/cybermend-bench --create-repo" >&2
  exit 1
fi

HF_BIN="$ROOT/.venv-harbor/bin/hf"
if [[ ! -x "$HF_BIN" ]]; then
  echo "Error: $HF_BIN not found. Run: python3 -m venv .venv-harbor && .venv-harbor/bin/pip install harbor" >&2
  exit 1
fi

# Verify HF login
if ! "$HF_BIN" auth status &>/dev/null; then
  echo "Error: not logged in to HuggingFace. Run: $HF_BIN login" >&2
  exit 1
fi

# Optionally create the dataset repo
if [[ "$CREATE_REPO" == "--create-repo" ]]; then
  echo "Creating dataset repo $REPO_ID ..."
  "$HF_BIN" repo create "$REPO_ID" --type dataset --yes || true
fi

echo "==> Generating registry.json ..."
python3 -B evaluation/configs/hf-registry.py "$REPO_ID"

echo "==> Uploading tasks/ ..."
"$HF_BIN" upload "$REPO_ID" tasks --repo-type dataset

echo "==> Uploading registry.json ..."
"$HF_BIN" upload "$REPO_ID" registry.json --repo-type dataset

echo "==> Uploading README.md ..."
"$HF_BIN" upload "$REPO_ID" README.md --repo-type dataset

echo ""
echo "Done. Dataset is available at:"
echo "  https://huggingface.co/datasets/$REPO_ID"
echo ""
echo "To run evaluations from HF, use the -hf configs:"
echo "  python3 -m benchkit.runs full evaluation/configs/full-run-hf.json"
