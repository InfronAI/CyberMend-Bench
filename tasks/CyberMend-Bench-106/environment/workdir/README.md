# Tenant job budgets

Job submitters book units from a tenant-specific pool.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/work-orders with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/work-orders/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/work-orders -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"units": 2}'
```

Positive integer allocations up to the remaining balance are valid. Other workspaces have independent budgets.

POST to the collection /preview route to inspect a proposal without publishing.

Workspace state, including existing installations, must be stored with access limited to the service account.
