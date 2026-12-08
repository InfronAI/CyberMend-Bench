# Account recovery challenges

Members allocate a one-time recovery challenge with a bounded expiration. The receipt contains a public challenge ID.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/recovery-requests with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/recovery-requests/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/recovery-requests -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"action": "request"}'
```

A challenge belongs to one account and may be redeemed exactly once during its half-open validity interval.

POST to the collection /preview route to inspect a proposal without publishing.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
