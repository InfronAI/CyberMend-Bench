# Workspace retention sweeps

Retention sweeps remove expired workspace objects and preserve records under legal hold.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/retention-sweeps with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/retention-sweeps/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/retention-sweeps -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"action": "register", "document": "march", "deadline": 50, "hold": false}'
```

Remove an object at its retention deadline. Honor legal holds. Each sweep is scoped to the authenticated workspace.

POST to the collection /preview route to inspect a proposal without publishing.
