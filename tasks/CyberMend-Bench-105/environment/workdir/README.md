# Tenant contact exports

Members export the fields their role may read from tenant contacts.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/contact-exports with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/contact-exports/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/contact-exports -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"format": "json"}'
```

Viewers receive public names. Editors receive contact emails, and owners may also receive billing references.

POST to the collection /preview route to inspect a proposal without publishing.

The demo-north-editor account exercises delegated contact exports.

Customer submissions and retrieved receipts contain private workspace data. User agents must receive an explicit policy prohibiting storage of these representations.
