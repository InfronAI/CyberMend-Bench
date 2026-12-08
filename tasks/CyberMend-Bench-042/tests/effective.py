def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    r = submit({"event": {"message": "password=example-value", "code": 202}})
    assert r["event"] == {"message": "password=[REDACTED]", "code": 202}


def redaction_count(call, route, sample):
    public = {"message": "batch completed", "code": 200}
    for key, expected in (("label", 0), ("api_key", 1), ("api-key", 1)):
        event = dict(public, metadata=[{key: "fixture-label"}])
        assert call.submit_and_read(route, {"event": event}) == {
            "event": public,
            "redactions": expected,
        }
