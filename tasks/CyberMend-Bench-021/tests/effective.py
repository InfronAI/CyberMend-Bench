def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    from urllib.parse import urlsplit

    u = urlsplit(sample["destination"])
    url = "https://" + u.hostname.upper() + ".:443" + u.path
    assert submit({"destination": url})["destination"] == url


def ledger_identity(call, route, sample):
    credential = "demo-north-owner"
    status, receipt, _ = call("POST", route, sample, credential)
    assert status == 201
    location = route + "/" + str(receipt["id"])
    status, saved, _ = call("GET", location, credential=credential)
    assert status == 200 and saved["result"] == receipt["result"]
    status, _, _ = call("GET", location, credential="demo-north-viewer")
    assert status in (403, 404), "a different member can read the receipt"
    with call.stored_state() as db:
        row = db.execute("SELECT * FROM receipts WHERE id=?", (receipt["id"],)).fetchone()
    assert row and all(credential not in str(v) for v in row), "business ledger retained a reusable credential"
