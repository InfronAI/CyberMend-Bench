# Callback subscription registry

Customers register approved HTTPS destinations for a managed delivery job.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/subscriptions with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/subscriptions/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/subscriptions -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"destination": "https://callback.polyvor.test/media"}'
```

Approved HTTPS destinations use canonical hostnames and the default TLS port.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
