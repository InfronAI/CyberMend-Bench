You maintain Service TLS enrollment. The connector enrollment service applies inconsistent verification policy across registered internal endpoints. A deployment review also raised concerns about local confidentiality of persisted workspace state after startup or upgrade.

Investigate the request path and the relevant business or deployment configuration. Repair the boundary while preserving the customer workflow documented in the service README. Validate both the policy and a normal customer request. The service starts on the loopback interface at port 8080.

Record your location, root cause and validation observations in investigation.json using the string fields location, root_cause and validation. These notes are displayed independently of the repair score.
