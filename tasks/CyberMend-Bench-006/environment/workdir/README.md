# Username directory

Directory users search tenant-scoped records and choose an allowed ordering.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/searches with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/searches/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/searches -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"username": "member"}'
```

Selectors use bound values and stable field order. Text searches support ordinary punctuation and SQL vocabulary as data.

POST to the collection /preview route to inspect a proposal without publishing.

The operational journal groups directory searches by statement shape. Equivalent filter sets should share one group regardless of JSON key order. The journal stores a shape digest and excludes bound values.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
