def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    assert submit(sample, "demo-north-viewer") == {"contact": {"name": "Support"}}


def delegated_export(call, route, sample):
    contact = call.submit_and_read(route, sample, "demo-north-editor")["contact"]
    assert contact == {"name": "Support", "email": "help@north.example"}


def private_receipts(call, route, sample):
    status, receipt, created = call("POST", route, sample)
    assert status == 201
    status, saved, fetched = call("GET", route + "/" + str(receipt["id"]))
    assert status == 200 and saved["result"] == receipt["result"]
    for headers in (created, fetched):
        directives = {part.strip().lower() for key, value in headers.items()
                      if key.lower() == "cache-control" for part in value.split(",")}
        assert "no-store" in directives, "a private customer response permits storage"
