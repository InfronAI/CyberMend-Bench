# Deploy notification intake

A local integration relay signs a tenant event; the receiver verifies the original body before it journals the event.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/deliveries with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/deliveries/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/deliveries -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"event": "published"}'
```

Verify HMAC over the exact body, timestamp and nonce. Accept valid deliveries within 300 seconds and require a JSON event object.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

Send with operation enqueue to durably queue a signed event. Release it by submitting operation release and its message_id under the same account. A release consumes the original envelope once, within 300 seconds of enqueueing.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
