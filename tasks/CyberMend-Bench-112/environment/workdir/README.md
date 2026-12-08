# Workspace preference forms

Same-site preference forms bind each change to a browser context before it is saved.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/preferences with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/preferences/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/preferences -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"action": "form"}'
```

A form change requires the registered HTTPS origin and the token issued for that member context.

POST to the collection /preview route to inspect a proposal without publishing.

Customer submissions and retrieved receipts contain private workspace data. User agents must receive an explicit policy prohibiting storage of these representations.
