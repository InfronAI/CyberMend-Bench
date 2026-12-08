# Client API inventory

Integrators resolve a supported API version before registering a customer binding.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/api-bindings with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/api-bindings/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/api-bindings -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"version": "v2", "at": 250}'
```

Resolve only registered visible APIs between publication and their exclusive retirement timestamp.

POST to the collection /preview route to inspect a proposal without publishing.

Workspace state, including existing installations, must be stored with access limited to the service account.
