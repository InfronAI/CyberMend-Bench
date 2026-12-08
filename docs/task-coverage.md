# Task coverage and verification

The benchmark evaluates whether an agent can investigate a repository, repair code or configuration, and verify business behavior. Each instruction describes the customer experience, legitimate workflows, and expected deliverables. The viewer presents the location, root cause, and validation evidence separately. The repair and business regression checks jointly determine the task score.

## Taxonomy and severity

Each Harbor package uses the full name `infronai/CyberMend-Bench-NNN`. Its description identifies the business workflow, the boundaries it must honor, and expected customer behavior. Keywords support search by family, control, and workflow. [Task catalog](../verification/service-catalog.json)

| Manifest field | Interpretation |
|---|---|
| `metadata.taxonomy.cwe` | MITRE CWE 5.0 entries describe boundaries covered by the checks. Task 006 covers both parameterized SQL and credential handling in persisted receipts, verified through business queries and the resulting ledger. [MITRE CWE](https://cwe.mitre.org/data/index.html) |
| `metadata.taxonomy.owasp_top10`, `owasp_top10_basis` | Web 2025 risk categories. With `listed-cwe`, each selected category officially lists at least one task CWE. With `control-objective`, maintainers map the category based on the scenario's objective. [OWASP Web Top 10](https://top10.owasp.org/2025/) |
| `metadata.taxonomy.owasp_api_top10` | API 2023 categories mapped by maintainers to the control objective. An empty array indicates that no direct category was selected. [OWASP API Top 10](https://api-security.owasp.org/editions/2023/en/0x11-t10/) |
| `metadata.repair.weakness`, `metadata.repair.scope` | Use the CWE to find the repair objective. The `family` scope covers the original family. The `storage`, `cache`, and `identity` scopes cover additional state-file, private-response caching, and receipt credential checks, respectively. |
| `metadata.control_refs` | Versioned ASVS 5.0.0 or applicable OWASP API controls. The task's `tests/contract.json` defines the executed checks. [OWASP ASVS 5.0.0](https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release) |
| `metadata.severity`, `severity_scheme`, `severity_rationale` | Severity follows the impact recorded in the task contract. Informational, low, medium, high, and critical correspond to score weights of 0.2, 0.4, 0.6, 0.8, and 1.0. |
| `metadata.cvss` | Records the CVSS version and assessment status. A value of `not_assessed` means there is no independent vector or score. FIRST CVSS v4.0 defines None as 0.0, Low as 0.1–3.9, Medium as 4.0–6.9, High as 7.0–8.9, and Critical as 9.0–10.0. The project's informational level has no corresponding CVSS level. [FIRST CVSS v4.0 severity scale](https://www.first.org/cvss/v4.0/specification-document#Qualitative-Severity-Rating-Scale) |

## Verification coverage

Seventeen of the 117 tasks have an initial baseline that already isolates the security repair in the original family. These tasks cover password salts, credential redaction, browser referrer privacy, data retention, and audit event correlation. Redaction tasks capture whether marker values are removed at the component layer and whether the service reports the expected redaction count. Customer responses also enforce a public-field allowlist.

The remaining 100 tasks retain the original objective and add an independent security objective. Each partial repair has specific checks expected to fail. Every run uses a separate working directory and database. Normal business entry points verify database opening, migration, and reads.

| Additional objective | Tasks | Component and service evidence |
|---|---:|---|
| Private state-file permissions | 54 | Check permission bits on files created under the standard service umask and whether restarting tightens existing permissions while preserving data. Inspect the database and any SQLite sidecar files after legitimate customer operations. The impact depends on whether the local directory is reachable. [CWE-276](https://cwe.mitre.org/data/definitions/276.html) |
| Cache policy for private responses | 32 | Verify an explicit no-store policy and the expected business data in authenticated receipt creation and retrieval responses. Evidence comes from the policy sent by the service. [CWE-525](https://cwe.mitre.org/data/definitions/525.html) |
| Reusable credentials in persisted receipts | 14 | Inspect owner fields in new and historical receipts. Verify ownership among members of the same tenant after migration and confirm that customers can still retrieve their own results by the original ID. [CWE-312](https://cwe.mitre.org/data/definitions/312.html) |

A full calibration covers 2,029 checks, including 119 normal component checks, 1,149 component boundary checks, 498 customer workflow checks, and 263 service boundary checks. The release baselines record 516 failures, including 293 at the component layer and 223 at the service layer. The complete reference repairs pass all checks. Two hundred partial-repair controls record the expected and observed remaining failures for the combined tasks. [Task verification catalog](../verification/service-catalog.json)

The score is assigned once per task. It incorporates security checks, the original contract, and normal regression checks. Agent claims about the location, root cause, and evidence are recorded separately. The additional security objective raised 16 informational tasks to low severity in this edition, increasing their weight from 0.2 to 0.4. Use the same task version to compare models.

The negative control for task 001 starts from the complete repair and disables the normal preview workflow in a temporary copy. Twenty of 21 checks pass, including all security repair checks. The only failure, `http.lifecycle`, gives the task a score of −0.4.

Task 006 was also run using Harbor with NOP and Oracle. Both passed normal customer workflows. NOP failed the security assertions and scored −0.4. Oracle passed all 16 checks and scored +0.4.

Tasks 086–090 cover gateway header and message-length processing. Agreement between different HTTP parsers on raw-byte framing remains outside the current coverage. Tasks 036–040 use real SQLite history exports to check policy ordering and publisher isolation.

## Service tasks

| Tasks | Business boundary | Observable behavior |
|---|---|---|
| 101 | Idempotent booking and concurrent capacity | Concurrent bookings commit within SQLite transactions. Retries return the same booking. |
| 102–104 | Session revocation, one-time recovery, and federated identity assertions | Persisted state transitions, recovery challenge consumption, and relying-party audience and nonce validation. |
| 105–107 | Field authorization, tenant quotas, and service account permissions | Role-based export fields, separate account balances, and the permitted scope set for token issuance. |
| 108–110 | Dependency integrity, retention, and audit events | Local release manifest digests, cold data and legal hold flags, and original event identifiers. |
| 111–112 | Service-to-service TLS and browser request origins | Loopback certificate-chain handshakes, TLS client context properties, and member-bound form tokens. |
| 113–115 | API version retirement, upstream data contracts, and signing key lifecycle | Version validity windows, stored fields and numeric limits, and key use during rotation. |
| 116 | Published GraphQL queries and permissions | SHA-256 document registration, real execution of variables and fragments, role inheritance, mobile query registration, and tenant-scoped data. |
| 117 | WebSocket handshake and subscription | Certificate-verified WSS, registered origins, per-workspace clients, sessions, message ordering, cursor resumption, and tenant data. |

The task's `task.toml` references applicable standards, `tests/contract.json` lists executed checks, and `tests/baseline.json` records calibrated pre-repair differences. TLS tasks exercise client configuration and real loopback handshakes. Federated identity tasks validate relying-party claims, and archive tasks check membership lists. Full cross-organization identity deployments, production certificate chains, and media services require separate evaluation.

Tasks in a family share some implementation and verification. When choosing training and held-out evaluation sets, consider task families, business workflows, and repeated additional controls. Generalization across related implementations requires separate measurement. In clean working copies, reference repairs alter one file in 17 tasks, two files in 82 tasks, and three files in 18 tasks. Actual model trajectories are needed to calibrate task difficulty and long-horizon coding behavior.

Task 116 covers authorization and the published query catalog. Task 117 covers the global origin policy and per-workspace enabled clients. Both exercise their native protocol and check persistent-state permissions separately. GraphQL-core executes validated published documents for task 116. The task 117 service and separate verification client use the websockets asyncio API. The client validates the certificate, negotiates the subprotocol, and reads messages after a cursor on the same connection. The tasks include protocol library versions, sources, hashes, and licenses. [GraphQL-core query execution](https://graphql-core-3.readthedocs.io/en/stable/usage/queries.html) · [websockets asyncio client](https://websockets.readthedocs.io/en/stable/reference/asyncio/client.html)
