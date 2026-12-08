# Access review journal

Reviewers record an attributable, structured tenant access decision.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/access-reviews with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/access-reviews/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/access-reviews -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"decision": "approved", "reference": "round-1"}'
```

Retain actor, tenant, decision and supplied event identifier. Error responses disclose only public request information.

POST to the collection /preview route to inspect a proposal without publishing.
