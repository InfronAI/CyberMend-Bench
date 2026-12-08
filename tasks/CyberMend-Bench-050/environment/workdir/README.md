# Artifact archive intake

Ingestion workers approve archive manifests before scheduling imports.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/archive-manifests with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/archive-manifests/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/archive-manifests -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"entries": [{"name": "guide.txt", "size": 4}]}'
```

Validate relative member names, kinds, links, duplicates, sizes and mode bits. Preserve empty, normal directory entries.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

Workspace state, including existing installations, must be stored with access limited to the service account.
