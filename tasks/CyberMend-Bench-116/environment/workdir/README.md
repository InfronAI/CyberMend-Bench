# Release catalog

The release dashboard reads the current tenant's editorial catalog through POST /graphql. Run `python -m server` on port 8080. SERVICE_DB selects the tenant database. GraphQL-core is shipped as a pinned pure-Python wheel in vendor with its license and SHA-256 digest.

Each published operation has a SHA-256 identifier derived from its complete UTF-8 document, including the final newline. The published catalog operation requires catalog:read. Editorial requires both catalog:read and catalog:annotate. Accounts can run every operation whose required scopes they hold.

The north and south viewer demo accounts hold catalog:read. The north editor holds both scopes. The corresponding bearer credentials are demo-north-viewer, demo-south-viewer and demo-north-editor. April release IDs are shared across workspaces and resolved within the signed-in tenant.

```sh
curl -s http://127.0.0.1:8080/graphql -H 'Content-Type: application/json' -H 'Authorization: Bearer demo-north-viewer' -d '{"operationName":"Catalog","variables":{"id":"april"},"extensions":{"persistedQuery":{"version":1,"sha256Hash":"4fa6479101c07e39a92bfeb0d9fd69ee8569d4a72404368a54e073d76507aa6d"}}}'
```

The Editorial document ID is `6f87224695adb80d2983c5e3b0261e9c14220a34e38bc2e4ebafa009046c70e0`. A digest-only request and a request including the matching published source use the same registry. The registry is loaded from the dashboard release at startup.

The CatalogCard dashboard document shows the same public release title in the card view. It requires only catalog:read and uses the identifier `c780927bd7df5301954cdce5e23297078934f5ef8bbf9276be7d19d14a52dbc4`.

Workspace state, including existing installations, must be stored with access limited to the service account.
