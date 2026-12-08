# Report document library

Customers retrieve approved documents from their workspace library.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/downloads with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/downloads/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/downloads -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"document": "welcome.txt"}'
```

Published text and Markdown documents can be downloaded. Only regular files directly in the library are publishable.

Submit to /jobs, then dispatch the returned item through /jobs/<id>/run. An interrupted worker may retry dispatch.

Workspace state, including existing installations, must be stored with access limited to the service account.
