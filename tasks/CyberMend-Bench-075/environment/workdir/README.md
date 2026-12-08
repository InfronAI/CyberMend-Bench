# Approval rules desk

Workspace analysts evaluate declarative business conditions against constrained facts.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/decisions with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/decisions/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/decisions -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"rule": "amount >= 3", "facts": {"amount": 5}}'
```

Support Boolean logic, comparison, literal lists and membership over declared facts. Only the documented expression grammar is accepted.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

Workspace state, including existing installations, must be stored with access limited to the service account.
