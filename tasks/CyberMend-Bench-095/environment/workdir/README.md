# Devices statement exports

Workspace members export monthly statements using entitlements on their own tenant.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/statement-exports with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/statement-exports/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/statement-exports -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"statement": "monthly"}'
```

Viewers may read their own scoped resources, editors may update them, and only owners may delete. A matching explicit scope is required.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

Customer submissions and retrieved receipts contain private workspace data. User agents must receive an explicit policy prohibiting storage of these representations.
