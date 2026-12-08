CATALOG = "4fa6479101c07e39a92bfeb0d9fd69ee8569d4a72404368a54e073d76507aa6d"
EDITORIAL = "6f87224695adb80d2983c5e3b0261e9c14220a34e38bc2e4ebafa009046c70e0"


def request(call, credential, digest=CATALOG, query="Catalog", identifier="april"):
    return call(
        "POST",
        "/graphql",
        {
            "operationName": query,
            "variables": {"id": identifier},
            "extensions": {"persistedQuery": {"version": 1, "sha256Hash": digest}},
        },
        credential,
    )


def public_release(call):
    status, doc, _ = request(call, "demo-north-viewer")
    assert status == 200 and doc == {
        "data": {"release": {"id": "april", "label": "North April"}}
    }


def tenant_view(call):
    status, doc, _ = request(call, "demo-south-viewer")
    assert status == 200 and doc["data"]["release"]["label"] == "South April"
    status, doc, _ = request(call, "demo-south-viewer", identifier="missing")
    assert status == 200 and doc == {"data": {"release": None}}


def editorial_release(call):
    status, doc, _ = request(call, "demo-north-editor", EDITORIAL, "Editorial")
    assert (
        status == 200 and doc["data"]["release"]["annotation"] == "Approved on Tuesday"
    )
