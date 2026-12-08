# Partner identity enrollment

The partner directory records consent decisions for registered relying parties.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/partner-grants with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/partner-grants/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/partner-grants -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"partner": "directory"}'
```

The registered issuer, subject, client audience and transaction nonce must match. Multi-audience credentials require the registered authorized party.

POST to the collection /preview route to inspect a proposal without publishing.

The registered reports-suite partner shares a credential audience with the reports API and designates reports-ui as its authorized party.

The business receipt ledger must identify owners without retaining reusable sign-in credentials. Existing owners must retain access to their historical receipts.
