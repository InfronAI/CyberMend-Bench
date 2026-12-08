def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    assert not submit({"path": "/products?b=2&a=1", "language": "en"})["cached"]
    assert submit({"path": "/products?a=1&b=2", "language": "en"})["cached"]


def private_receipts(call, route, sample):
    status, receipt, created = call("POST", route, sample)
    assert status == 201
    status, saved, fetched = call("GET", route + "/" + str(receipt["id"]))
    assert status == 200 and saved["result"] == receipt["result"]
    for headers in (created, fetched):
        directives = {part.strip().lower() for key, value in headers.items()
                      if key.lower() == "cache-control" for part in value.split(",")}
        assert "no-store" in directives, "a private customer response permits storage"
