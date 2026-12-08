# Release artifact approvals

Release engineers verify an artifact from a local, pinned release manifest before recording approval.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/artifact-approvals with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/artifact-approvals/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/artifact-approvals -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"artifact": "guide-v1"}'
```

Only artifacts from the registered repository with matching SHA-256 bytes may receive an approval.

POST to the collection /preview route to inspect a proposal without publishing.

Channel stable publishes guide-v1. Channel handbook publishes handbook-v2 from the registered release manifest. Both are approved against the digest supplied by the publisher.

Workspace state, including existing installations, must be stored with access limited to the service account.
