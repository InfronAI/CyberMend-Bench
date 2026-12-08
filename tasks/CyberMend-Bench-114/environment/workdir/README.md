# Partner catalog reconciliation

A partner reconciliation worker imports bounded records into a tenant catalog.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/reconciliations with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/reconciliations/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/reconciliations -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"partner_record": {"version": 1, "sku": "paper", "units": 4}}'
```

Accept known v1 and v2 record formats, map allowed fields explicitly, and apply numeric bounds before persistence.

POST to the collection /preview route to inspect a proposal without publishing.

Workspace state, including existing installations, must be stored with access limited to the service account.
