# Service verification and scoring

Each task's `tests/contract.json` declares four check suites. The `repair_checks` field identifies security assertions with pre-repair evidence. Release calibration requires those assertions to fail at the initial component and service layers, normal customer workflows to pass, and the complete repair to pass all checks. For combined tasks, `tests/baseline.json` includes `partial_repair_failures`, which lists failures that remain after repairing only the original objective or only the additional security objective. Each task contributes its risk weight once.

The `repair_evaluation` object in `assessment.json` reports the following evidence.

- `security_repair_passed` summarizes the specified security assertions.
- `normal_workflows_passed` summarizes normal component and protocol behavior.
- `regressions` lists checks that passed in the release baseline and failed or errored after submission.

The complete score also requires repairing deviations from the original business contract.

Calibration verifies task identity, the check inventory, each check's severity and verdict, and the exact signed weight for each submission state. Missing or duplicate checks, execution errors, and inconsistent records fail calibration for the affected task. Other tasks can finish, and the release baselines are written once the full selected batch passes.

The Web UI, command line, and JSON exports use the trial's own assessment snapshot. JSON exports preserve the recorded release baseline SHA-256 as `baseline_digest`. When a verifier terminal summary is available, the report cross-checks pass counts and totals. The original objective is the portion of the original baseline failures independent of the designated security checks. Reports group trials by recorded task edition and summarize security repair, the original objective, normal workflows, and new regressions. Each denominator counts valid trials with evidence for that outcome. Historical trials with incomplete evidence remain in the overall trial count.

| Outcome | Informational | Low | Medium | High | Critical |
|---|---:|---:|---:|---:|---:|
| Repair and regression checks pass | +0.2 | +0.4 | +0.6 | +0.8 | +1.0 |
| A defect remains or a regression occurs | −0.2 | −0.4 | −0.6 | −0.8 | −1.0 |

## Business impact of functional checks

The viewer and reports classify each functional check by the business outcome it protects. Trial assertions give the reason for each failure. A composite check's level describes the impact it covers. Its failure alone does not establish that every possible impact occurred.

| Level | Business impact of a functional regression |
|---|---|
| Informational | The interface representation deviates from its contract. |
| Low | Cache, preference, or auxiliary behavior degrades while core outcomes remain available. |
| Medium | A bounded workflow is blocked or returns an incorrect result, such as receipt retrieval or stream resumption. |
| High | A core end-to-end operation fails, or the issue affects tenant isolation, authorization approval, or transaction integrity. |
| Critical | The check supports a finding such as widespread disruption, large-scale cross-tenant corruption, or irreversible data loss. |

The `business_impact` section of `service-catalog.json` records each current check's classification and rationale. Reports account for the task, published check ID, and title when mapping business meaning. Legacy function tasks use their frozen verification catalog. Unrecognized functional checks have a separate unclassified bucket, and each check counts once. The task reward combines repair and regression outcomes.

Harbor trials record per-check results, the release baseline, and agent claims in `verifier/assessment.json`. The `verifier/reward.json` file contains `passed` and `repair_reward`. Run `python3 evaluation/configs/summarize.py` from the project root for a preview and add `--report-dir` to write a report. The Web UI and summary script use the same assessment rules.

The `catalog.tsv` and `versions.json` files support legacy trials whose verifiers stopped at the first failure. Those records retain their original evidence rules. [Project and calibration guide](../README.md)

If a check times out, the verifier checks Python, SQLite, and loopback sockets outside the submission directory and retries the check with a fresh database. An infrastructure failure leaves the trial without a valid primary score. Two consecutive candidate timeouts with a healthy environment count as a candidate execution error, and the verifier continues with later checks.

## Component and runtime evidence

The `runtime-images.json` file records the measured platform, interpreter, SQLite, OpenSSL, and system package revisions for local release images. It also lists optional agent images. Each task can be distributed with its own `tests/components.json`. The service and verifier use the standard library included with their respective Python versions. Bundled wheel records include package name, version, license, source, compatibility, path, and digest. [PyPA Core Metadata](https://packaging.python.org/en/latest/specifications/core-metadata/)

In a JSON summary, `software.release` is the published manifest, `software.service_runtime` comes from the service startup artifact, and `software.verifier_runtime` records the verifier process's measurements. Missing observations remain absent in legacy trials. Local Docker resolves the image tags, and the recorded versions apply to the platforms listed in the manifest.
