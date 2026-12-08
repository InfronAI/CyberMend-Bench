# Evidence attachment intake

Customers submit typed attachment contents and receive a persistent digest receipt.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/attachments with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/attachments/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/attachments -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"name": "entry.json", "content": "{\"name\":\"Guide\"}", "type": "application/json"}'
```

Validate basename, extension, declared type, content signature, permitted JSON fields and byte-size limit.

Submit to /jobs, then dispatch the returned item through /jobs/<id>/run. An interrupted worker may retry dispatch.

Workspace state, including existing installations, must be stored with access limited to the service account.
