# Worker event journal

Operators persist sanitized event details for support review.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/journal-entries with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/journal-entries/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/journal-entries -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"event": {"message": "completed", "code": 200}}'
```

Nested maps and sequences preserve public context. Credential fields and credential-shaped text are redacted before storage.

Submit to /jobs, then dispatch the returned item through /jobs/<id>/run. An interrupted worker may retry dispatch.

The receipt includes the count of fields changed by redaction. The count includes nested metadata. Only the public message and numeric code may appear in the event projection.
