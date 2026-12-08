# Webhook subscription registry

Customers register approved HTTPS destinations for a managed delivery job.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/subscriptions with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/subscriptions/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/subscriptions -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"destination": "https://webhook.polyvor.test/media"}'
```

Approved HTTPS destinations use canonical hostnames and the default TLS port.

Supply an Idempotency-Key header to retrieve the original receipt when retrying a write.

Workspace state, including existing installations, must be stored with access limited to the service account.
