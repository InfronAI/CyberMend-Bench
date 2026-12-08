# Internal catalog gateway

The gateway forwards language preferences to a loopback catalog origin and records the resulting translation.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/catalog-translations with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/catalog-translations/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/catalog-translations -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"languages": ["en"]}'
```

Repeated language preferences retain their order. Message framing fields must have a single unambiguous meaning.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

Workspace state, including existing installations, must be stored with access limited to the service account.
