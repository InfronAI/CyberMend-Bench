# Documentation browser front end

The page service applies route-specific browser policy when it generates a customer response.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/pages with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/pages/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/pages -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"page": "/"}'
```

A fresh nonce and the documented CSP, transport, framing, MIME, referrer and permissions controls are required on supported pages.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.
