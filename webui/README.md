# Harbor evaluation viewer

Start the viewer from the project root with Python 3.11 or newer.

```sh
python3 -m webui
```

Open <http://127.0.0.1:8771/>. The viewer reads `evaluation/jobs/` by default. Use `--jobs-dir` to choose another Harbor results directory and `--port` to change the port. The run list and open detail refresh once a second. The viewer skips a poll while the previous request is pending. The refresh button fetches an update immediately.

Select a job in the sidebar and open a task in the trial table to see its instructions, trajectory, and verification results. Detail links retain the job, trial, and selected tab. Each job has its own statistics, including resumed runs and retries. Scored service trials use `passed` for their pass rate and display the repair reward separately. Legacy single-reward trials pass with a reward of at least 1. An exception can appear alongside a valid score.

## Scoring views

- The trial pass-rate view includes a strict result and five risk thresholds. The overall result includes the original objective and all required checks. Security repair counts only the specific repair checks identified and supported by the trial snapshot. Business functionality covers normal workflow and interface checks. Each subcategory includes scored trials with a determinate result and at least one applicable check.
- The threshold rows cover informational and above, low and above, medium and above, high and above, and critical only. A failed or errored applicable check fails the trial. Partial evidence with no known failure is counted separately. The overall column treats a threshold with no applicable checks as passing. The two subcategories exclude those trials.
- A new business regression counts once per trial if an eligible business check passed in a recorded baseline and failed or errored after submission. Historical trials without a designated repair list can still show individual business results.
- Check-level rates display all checks, security checks, and business checks. The rate divides passes by the sum of passes and failures. A zero denominator displays an em dash. The risk breakdown also lists errors, unexecuted checks, and checks with insufficient evidence.
- The verification detail shows security repair, the original objective, normal business behavior, and new regressions from the trial snapshot. It lists remaining check IDs and displays the baseline SHA-256 when available. The viewer prefers the first user instruction recorded in the trajectory and labels the current repository instructions when it uses them as a fallback.

## Task catalog

Open <http://127.0.0.1:8771/#page=tasks> to search by task ID, service name, keyword, or CWE and filter by family and risk level. The sidebar groups tasks by family and expands the selected task's family. Task details cover the current release specification, business impact, taxonomy, images, dependencies, resources, and verification coverage. Catalog filters and task details can be shared through their links. Historical results use their own verification snapshots.

## Leaderboard

Open <http://127.0.0.1:8771/#page=leaderboard> to filter by experiment round and rank by strict overall, security repair, or business functionality pass rate. Filters are included in the URL. Equal rates share a rank. Oracle and NOP are displayed separately as baselines.

For each agent and model, the leaderboard uses the latest completed valid score per task within the selected runs. If a finish time is missing, it falls back to the trial or job start time. Run and trial IDs break timestamp ties consistently. The selected rate counts tasks with a determinate result. Coverage uses the number of distinct appeared tasks as its denominator. Expand the source runs to inspect them. Different rounds may use different task editions.

## Evaluation records

Single-task jobs are grouped under their task, for example `evaluation/jobs/CyberMend-Bench-001/<agent>/<model>/<run>/`. A named batch adds a level under the task, as in `evaluation/jobs/CyberMend-Bench-001/exp002/oracle/no-model/<run>/`. Multi-task jobs are grouped by experiment, for example `evaluation/jobs/full/<agent>/<model>/<run>/`. Model names encode slashes as `%2F` on disk. The viewer decodes them for display.

```sh
python3 -m benchkit.runs CyberMend-Bench-001 evaluation/configs/smoke-001.json
python3 -m benchkit.runs full evaluation/configs/full-run.json
```

Each run gets a UTC timestamp and a unique suffix. Add `--dry-run` to preview its path. The sidebar groups runs by experiment round, agent, and model, and includes a status filter and search. Numbered retries appear under their original round. The historical full runs for exp003 appear under their release round. Older or shortened links work when they identify a unique run. Summarize one task with `python3 evaluation/configs/summarize.py evaluation/jobs/CyberMend-Bench-001`.

The sidebar's delete control supports a round, agent, model, or individual run. A filtered selection covers only matching completed runs. The confirmation shows each selected path once. On confirmation, the viewer moves the runs into `.trash/<batch>/` under the results directory and preserves their relative paths. Move a run back to its original path to restore it.

## Submission changes

Open the changes view from the trial table or trial detail to inspect a unified or side-by-side diff. Files can be collapsed. The two line numbers refer to the before and after versions.

The Docker presets capture the actual `/app` baseline when the container starts. Harbor collects the submitted working tree after the agent and before verification. The snapshots are stored as `artifacts/patch/before/` and `artifacts/patch/after/`, with collection manifests used to verify completeness. The diff excludes Git metadata and Python caches. Binary and large files are listed by change status.

For older trials without snapshots, the viewer can reconstruct a partial diff from successful Claude Code Write and Edit tool results and label its source. Shell edits may be absent. The viewer shows missing evidence when it has no recorded writes, and reports no changes when two complete snapshots match.

## Task environment

Independent tasks live under `tasks/`. The service exposes its health check and customer API on port 8080. Standard model presets use the local `cdb-prebaked:py312` agent image. A separate verifier uses a digest-pinned Python image and reads the submission Harbor restores into `/app`. The verification view shows the release baseline, per-check submission results, and the agent's location, root-cause, and regression evidence.
