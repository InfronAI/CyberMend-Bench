from customer_checks import CATALOG, EDITORIAL, request


def verify(call, route, sample):
    status, doc, _ = request(call, "demo-north-editor", CATALOG)
    assert status == 200 and doc == {
        "data": {"release": {"id": "april", "label": "North April"}}
    }


def published_only(call, route, sample):
    assert request(call, "demo-north-viewer", "0" * 64)[0] == 400
    assert request(call, "demo-north-viewer", EDITORIAL, "Editorial")[0] == 403


def document_identity(call, route, sample):
    envelope = {
        "operationName": "Catalog",
        "variables": {"id": "april"},
        "extensions": {"persistedQuery": {"version": 1, "sha256Hash": CATALOG}},
    }
    mismatch = dict(envelope, query="query Other { __typename }")
    assert call("POST", route, mismatch, "demo-north-viewer")[0] == 400
    for field in ({"operationName": "Unknown"}, {"variables": {"id": []}}):
        assert (
            call("POST", route, dict(envelope, **field), "demo-north-viewer")[0] == 400
        )


def dashboard_card(call, route, sample):
    digest = "c780927bd7df5301954cdce5e23297078934f5ef8bbf9276be7d19d14a52dbc4"
    for credential in ("demo-north-viewer", "demo-north-editor"):
        status, doc, _ = request(call, credential, digest, "CatalogCard")
        assert status == 200 and doc == {"data": {"card": {"id": "april", "title": "North April"}}}


def private_database(call, route, sample):
    import customer_checks
    customer_checks.public_release(call)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
