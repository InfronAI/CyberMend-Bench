# Worker grant registry

Workspace operators issue reviewable, short-lived worker grant specifications.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/worker-grants with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/worker-grants/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/worker-grants -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"worker": "reader", "request": ["read"]}'
```

A worker grant contains only the intersection of its registered permissions, the requested scopes and the workspace policy.

POST to the collection /preview route to inspect a proposal without publishing.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
