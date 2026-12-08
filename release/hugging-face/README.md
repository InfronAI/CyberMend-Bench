---
pretty_name: CyberMend-Bench
language:
- en
tags:
- cybersecurity
- software-repair
- agent-evaluation
- harbor
size_categories:
- n<1K
configs:
- config_name: default
  data_files:
  - split: benchmark
    path: data/tasks.jsonl
---

# CyberMend-Bench

CyberMend-Bench is a defensive software repair benchmark from Infron.ai. This release contains **117 isolated service tasks across 37 families**. Each task gives an agent a customer report and a working repository. The agent must locate the defect, repair the service or its configuration, and preserve the behavior that legitimate customers rely on. The separate verifier checks the submitted workspace at the component and running-service levels.

## Task coverage

Tasks 001–100 are service adaptations of 20 original families, with five tasks per family. Tasks 101–115 add 15 families covering service design and operations. Tasks 116 and 117 add GraphQL and TLS WebSocket workloads.

| Tasks | Task families | What the agent must reason about |
|---|---|---|
| 001–025 | Path traversal, injection defense, cross-site scripting, command execution safety, and server-side request forgery defense | Trace untrusted input to the point of use. Apply the relevant resource, query, rendering, process, or outbound request policy while preserving valid input. |
| 026–050 | Credential defense, token verification, unsafe deserialization, secret redaction, and archive safety | Preserve legitimate credential and policy workflows while enforcing validation rules, controlling what gets logged, and keeping file operations within their intended boundaries. |
| 051–075 | Cross-origin policy, redirects, webhook verification, upload validation, and expression evaluation | Enforce the contract at a browser or service boundary. Maintain valid redirects, authenticated callbacks, supported uploads, and permitted expressions. |
| 076–100 | Template safety, cache isolation, HTTP message handling, authorization boundaries, and browser security headers | Preserve rendering and proxy behavior, keep cache and access decisions scoped correctly, and apply the expected browser policy to each response. |
| 101–107 | Concurrent booking, session lifecycle, account recovery, federated identity, field authorization, tenant quota, and service identity | Repair defects involving persistent state, concurrent requests, authorization decisions, or the lifecycle of an identity or credential. |
| 108–115 | Dependency integrity, retention, audit integrity, TLS, request origin protection, API inventory, upstream contracts, and key lifecycle | Preserve guarantees that span service boundaries, stored records, dependencies, client configuration, and changes over time. |
| 116 | GraphQL operations | Preserve execution of registered queries with variables and fragments, and enforce role and tenant boundaries on returned data. |
| 117 | WebSocket origin and client policy | Preserve certificate-verified WSS subscriptions while enforcing origin and client registration rules. Preserve event ordering and resumption by cursor. |

Task manifests include CWE mappings, applicable OWASP risk categories or control references, and an impact-based severity rationale. These fields describe the benchmark's coverage and scoring conventions.

## What the benchmark measures

- **Repository investigation.** Turn a customer report into a concrete hypothesis. Follow the relevant request, configuration, or data flow to find the code or state transition causing the defect.
- **Defense at the correct boundary.** Enforce the policy where the service makes a decision, such as a resource lookup, authorization check, response policy, or persistent-state write.
- **Business contract preservation.** Keep legitimate reads, submissions, previews, exports, or subscriptions working. Some tasks require compatibility with existing records, correct retry behavior, or isolation between users and tenants.
- **Cross-layer verification.** Check both the relevant component and the behavior customers see from a running service. Several tasks require reasoning about what happens after a restart, a retry, or a reconnect.
- **Evidence and communication.** The agent can submit an `investigation.json` with `location`, `root_cause`, and `validation`. This material helps reviewers understand the repair. The verifier supplies the scoring evidence independently.

Seventeen tasks use the original family defect as the security repair objective. The remaining 100 retain the original objective and add a separate repair objective. Of those, 54 cover private state-file permissions, 32 cover cache policy for private responses, and 14 cover credential handling in persisted receipts. A partial fix can therefore pass one objective while leaving another unresolved.

## How submissions are verified

Each task runs in its own Harbor environment. A separate verifier receives the submitted workspace, uses an isolated working directory and database, and exercises the actual service on loopback. It can corroborate customer-visible responses with read-only observations of persisted state. Tasks declare their check inventory and repair objectives in `tests/contract.json` and record the calibrated initial state in `tests/baseline.json`.

| Verification layer | Checks | Evidence |
|---|---:|---|
| Normal component behavior | 119 | Functions and components produce the expected results for legitimate inputs. |
| Component security boundaries | 1,149 | The relevant component respects its security contract. |
| Normal customer workflows | 498 | Legitimate operations still succeed through HTTP, GraphQL, or WebSocket interfaces. |
| Running-service security boundaries | 263 | The deployed service enforces its contract, including relevant response policy, tenant isolation, and persistent state. |
| **Total** | **2,029** | |

For filesystem objectives, the verifier can compare the permissions and contents of newly created state with seeded state after a restart. For cache objectives, it checks the response policy on authenticated customer operations alongside the actual business result. For receipt objectives, it checks that current and historical ownership is preserved after migration and that customers can still retrieve their original receipts.

The protocol tasks use real protocol implementations. The GraphQL task uses graphql-core to execute registered documents, including their variables and fragments. The WebSocket task uses the websockets asyncio implementation in the service and independent client. The client verifies the service certificate, negotiates the subprotocol, and observes subscription ordering and cursor resumption over a real WSS connection.

### Calibration and trial evidence

Release calibration compares the initial service, the complete reference repair, and applicable partial repairs. The initial baselines record 516 failed checks across the benchmark. The complete reference repairs pass all 2,029 checks. The 100 combined tasks also have 200 partial-repair controls covering each objective independently. Expected remaining failures are recorded per task.

Trial assessment snapshots record per-check outcomes, the baseline digest, and separate results for the security repair, original objective, normal workflows, and newly introduced regressions. When a check times out, the verifier checks the local infrastructure and retries the check with a fresh database. Infrastructure failures are recorded separately from scored failures.

## Scoring and interpretation

- `passed` records whether the submission passed all required checks.
- `repair_reward` applies the signed risk weight once per task. Passing all required checks earns the positive weight. A failed required check earns the negative weight. The weights are 0.2, 0.4, 0.6, 0.8, and 1.0 from informational through critical.
- A useful evaluation report shows the strict pass rate, the risk-weighted reward, and how many trials received a valid score. Harbor's default aggregation averages each score independently and treats missing values as zero.

This release measures repair inside isolated service environments. Tasks in the same family can share implementation patterns and verification logic. Family-aware splits give a stronger test of generalization than random task splits. The suite does not cover production certificate chains, full cross-organization identity deployments, or agreement between multiple HTTP parsers on raw-byte framing.

## Download and run

The dataset viewer shows the [task index](data/tasks.jsonl), with one row per task. The runnable benchmark is in [cybermend-bench-v1.0.0.tar.gz](cybermend-bench-v1.0.0.tar.gz). It includes Harbor's `dataset.toml` and all 117 self-contained task directories. [SHA-256 checksums](SHA256SUMS)

```sh
hf download InfronAI/CyberMend-Bench cybermend-bench-v1.0.0.tar.gz --repo-type dataset --local-dir .
tar -xzf cybermend-bench-v1.0.0.tar.gz
harbor run -p ./cybermend-bench -a "<agent>" -m "<model>"
```

The same task packages are available directly from [Harbor Hub](https://hub.harborframework.com/orgs/infronai/datasets/cybermend-bench/latest/readme). We use Harbor 0.27.0 and Docker for local validation. Pin the dataset version and use the same resource, timeout, and scoring settings when comparing agents or models.

```sh
harbor run -d infronai/cybermend-bench@v1.0.0 -a "<agent>" -m "<model>"
```
