# Notification publishing desk

Editors publish linked cards with a byline and body.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/publications with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/publications/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/publications -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"byline": "Ada", "text": "July", "link": "https://notification.polyvor.test/news"}'
```

Escape bylines and body text for HTML, and permit HTTPS links to the configured publication host.

Submit to /jobs, then dispatch the returned item through /jobs/<id>/run. An interrupted worker may retry dispatch.

Customer submissions and retrieved receipts contain private workspace data. User agents must receive an explicit policy prohibiting storage of these representations.
