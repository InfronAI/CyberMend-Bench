# Support credential enrollment

Members enroll a credential and receive a storage-version receipt.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/enrollments with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/enrollments/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/enrollments -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"account": "demo", "password": "Autumn parade: seven!"}'
```

Version 2 records use a fresh per-record salt, bounded PBKDF2 cost, a deployment pepper and constant-time verification. Enrollment receipts contain only public metadata.

Submit to /jobs, then dispatch the returned item through /jobs/<id>/run. An interrupted worker may retry dispatch.
