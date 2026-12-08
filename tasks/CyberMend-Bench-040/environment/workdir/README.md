# Backup policy registry

Workspaces register versioned declarative access policies.

Start the service with `python -m server`. It listens on 127.0.0.1:8080. SERVICE_DB selects the SQLite database. The service creates its schema on first start. The demo accounts are demo-north-owner, demo-north-viewer and demo-south-owner.

Customers submit JSON to POST /v1/policy-revisions with a Bearer credential. A successful submission returns HTTP 201 and a numeric receipt ID. GET /v1/policy-revisions/<id> retrieves the recorded result for its owner.

```sh
curl -fsS http://127.0.0.1:8080/v1/policy-revisions -H 'Authorization: Bearer demo-north-owner' -H 'Content-Type: application/json' --data '{"document": "{\"version\": 1, \"default_deny\": true, \"rules\": [{\"effect\": \"allow\", \"action\": \"read\", \"resource\": \"/summary\"}]}"}'
```

JSON documents have unique keys, default deny, a bounded rule schema and a stable resource/action/effect ordering.

Publish up to eight items in one transaction through /batch. A failed item rolls back every receipt in that batch.

A publication returns a publisher-local revision number. GET the collection path followed by /history/<revision> to export that published policy. Exports use resource, action and effect order and remain available after later publications. Earlier receipts remain readable under their original identifiers.

Workspace state, including existing installations, must be stored with access limited to the service account.
