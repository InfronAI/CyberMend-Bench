# CyberMend-Bench

CyberMend-Bench evaluates defensive software repair in Web APIs, backend services, and middleware. An agent investigates a customer report in an isolated Harbor task, repairs the code or configuration, and validates normal behavior. Infron.ai authored the 117 tasks across 37 task families. Tasks 001–100 are service adaptations of the original 20 families. Tasks 101–115 expand coverage of identity lifecycle, concurrency, service-to-service trust, and data governance. Tasks 116 and 117 cover GraphQL and TLS WebSocket subscriptions. [Task coverage and verification](docs/task-coverage.md)

![CyberMend-Bench evaluation method. A repair agent submits a patch that an independent verifier checks against security assertions, the original service objective, and normal customer workflows.](docs/assets/evaluation-method.svg)

*Figure 1. The verifier scores the repair and normal operation together. The negative control shows how a broken customer workflow changes the score even when the security assertions pass. [Scoring and calibration evidence](docs/task-coverage.md#verification-coverage).*

| Workflow | Entry points |
|---|---|
| Develop and debug tasks | `tasks/` contains the task sources. `benchkit/` and `verification/` contain the calibration, inventory, grading, and test tools. |
| Package and publish to Harbor Hub | `release/harbor-hub/` contains the dataset manifest, Hub README, and relative links to the task sources. |
| Run batch evaluations and inspect results | `evaluation/configs/` contains Harbor presets and scripts. `evaluation/jobs/` stores raw runs, and `evaluation/reports/` stores summaries. The local viewer is available through `python3 -m webui`. |

Run the examples from the project root. The task environment uses Docker and Harbor 0.27.0. To set up the CLI in a new checkout, run `python3 -m venv .venv-harbor` and `.venv-harbor/bin/python -m pip install harbor==0.27.0`.

## Develop and test a task

Run one task with its reference solution. The Oracle run should pass. A NOP run provides a comparison against the original task.

```sh
.venv-harbor/bin/harbor run -p tasks/CyberMend-Bench-091 -a oracle --jobs-dir evaluation/jobs/CyberMend-Bench-091/oracle/no-model
```

To debug the customer service locally, open the task's `environment/workdir/` and follow its README. The default port is 8080. Set `SERVICE_DB` to use a temporary database.

```sh
cd tasks/CyberMend-Bench-091/environment/workdir
SERVICE_DB=/tmp/statement-demo.sqlite python3 -B -m server
```

The standard task budget is 40 minutes for the agent and 10 minutes for building its environment. The service and separate verifier each have 2 GiB, except the task 045 service, which has 4 GiB. Verifier time limits range from 10 to 26 minutes and appear in `verifier.timeout_sec`. Claude Code presets allow an additional 30 minutes for setup. Two retry presets allow 50 minutes for the agent. The single-task retry for 045 gives each container 4 GiB.

```sh
python3 -B -m benchkit.catalog --check
python3 -B -m unittest discover -s verification
python3 -B -m benchkit.calibrate --workers 4
```

Calibration uses temporary workspaces, separate databases, and dynamic loopback ports. It checks the initial state, the complete reference repair, and applicable partial repairs. Pass explicit paths under `tasks/` to calibrate a subset. After a task change, review the differences, run calibration with `--write-baselines` to update its baseline, and regenerate the catalog with `python3 -B -m benchkit.catalog`.

Use `python3 -B -m benchkit.components --capture-images` when changing runtime images and `--check-images` to verify the local images. Use `--write` after changing dependencies or imports to update the per-task manifests. To verify the frozen baselines without external network access, use the existing pinned image in Docker.

```sh
docker run --rm --network none --mount "type=bind,src=$PWD,dst=/bench,readonly" -w /bench \
  python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 \
  python -B benchkit/calibrate.py --workers 3
```

## Package for Harbor Hub

The local release manifest declares `infronai/cybermend-bench` version `1.0.0`. It references the existing task directories in this checkout. Update content digests after editing a task or preparing a new release.

```sh
.venv-harbor/bin/harbor sync ./release/harbor-hub
.venv-harbor/bin/harbor lint ./release/harbor-hub/CyberMend-Bench-*
```

For delivery to Harbor Hub, sign in to an account with permission to publish under `infronai`. The command below publishes the dataset and its local tasks as a private release for new packages. [Harbor Hub publishing and visibility](https://docs.harborframework.com/harbor-hub/publish)

```sh
.venv-harbor/bin/harbor publish ./release/harbor-hub --private --tag v1.0.0
```

## Publish to Hugging Face

The 117 tasks can be hosted as a Hugging Face dataset and consumed by Harbor via its Git-task support. Upload `tasks/`, a generated `registry.json` manifest, and this README to a dataset repo:

```sh
# Log in once (creates ~/.cache/huggingface/token)
.venv-harbor/bin/hf login

# Upload to a new or existing dataset repo
bash evaluation/configs/hf-upload.sh infron/cybermend-bench --create-repo
```

`hf-upload.sh` runs `evaluation/configs/hf-registry.py` to build `registry.json` (a Harbor dataset manifest listing every task as a `GitTaskId` pointing at the HF repo), then uploads `tasks/`, `registry.json`, and `README.md`.

To run an evaluation that pulls tasks from the HF dataset instead of the local `tasks/` directory, use the `-hf` config variants (or generate one with `hf-make-config.py`):

```sh
# Dry-run the full benchmark from Hugging Face
python3 -m benchkit.runs full evaluation/configs/full-run-hf.json --dry-run

# Single-task smoke run from Hugging Face
python3 -m benchkit.runs CyberMend-Bench-001 evaluation/configs/smoke-001-hf.json --dry-run

# Convert any local config to pull from HF
python3 evaluation/configs/hf-make-config.py \
  evaluation/configs/full-run.json \
  evaluation/configs/full-run-hf.json --repo infron/cybermend-bench
```

The HF config sets the dataset `repo` to `https://huggingface.co/datasets/<repo>` with `path: tasks`; Harbor clones the repo and discovers tasks under `tasks/*/task.toml`. The Docker compose overlays (`compose-overlay.yaml`, `patch-compose.yaml`) remain local references in `evaluation/configs/`.

## Run batch evaluations and inspect results

```sh
python3 -m benchkit.runs full evaluation/configs/full-run.json --dry-run
python3 -m webui
python3 evaluation/configs/summarize.py
```

Remove `--dry-run` to start the configured evaluation. Open <http://127.0.0.1:8771/> to browse runs, task specifications, and scores. Evaluation configs live in `evaluation/configs/`, runs in `evaluation/jobs/`, and reports in `evaluation/reports/`. [Web UI guide](webui/README.md)

## Scoring and reproducibility

The `service-v3` edition includes 17 tasks whose original family provides the security repair objective. The remaining 100 retain their original objective and add an independently repairable security issue. The verifier observes normal customer interactions and uses read-only checks for supporting evidence. It scores the complete repair and normal business behavior together. [Scoring and evidence guide](verification/README.md)

The task contract lists required checks in `tests/contract.json`. Trial assessment snapshots record security repair, the original objective, normal workflows, and newly introduced regressions. The signed task reward uses the assigned risk weight once. Agents can submit an `investigation.json` with `location`, `root_cause`, and `validation`. The viewer distinguishes these claims from verifier evidence.

Each task references its software manifest through `metadata.component_manifest`. It records the service and verifier images, measured platform and versions, middleware, Python standard-library modules, and bundled wheels. Wheel metadata and lock files identify the package, version, supported Python versions, license files, source, and SHA-256. [Task catalog](verification/service-catalog.json)

The default image was measured on Linux/arm64 with CPython 3.12.16, SQLite 3.46.1, and OpenSSL 3.5.9. The GraphQL task bundles graphql-core 3.3.2. The WebSocket task bundles websockets 17.4 in both environments. Trial artifacts capture service runtime details in `artifacts/environment/runtime.json`. The verifier records its own measured environment and release metadata in `verifier/assessment.json`. [Runtime image records](verification/runtime-images.json) · [WebSocket manifest](tasks/CyberMend-Bench-117/tests/components.json)
