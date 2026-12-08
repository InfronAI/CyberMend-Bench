# Service TLS enrollment

Operators enroll trusted internal HTTPS client profiles before deploying a connector.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/transport-profiles with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/transport-profiles/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/transport-profiles -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"service": "catalog.internal.test"}'
```

Build a TLS client context that requires certificates, hostname checks and TLS 1.2 or newer. Only the registered service names are eligible.

POST to the collection /preview route to inspect a proposal without publishing.

Enrollment negotiates TLS over a loopback socket. The bundled certificates and origin key belong to this offline test fixture.

Workspace state, including existing installations, must be stored with access limited to the service account.
