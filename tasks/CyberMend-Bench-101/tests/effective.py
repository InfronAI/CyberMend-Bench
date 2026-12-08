def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    from concurrent.futures import ThreadPoolExecutor

    p = {"request_id": "same-delivery", "units": 3}
    with ThreadPoolExecutor(max_workers=3) as workers:
        replies = list(workers.map(lambda _: submit(p), range(3)))
    assert all(x == replies[0] for x in replies)
    assert submit({"request_id": "remaining", "units": 5})["reserved"] == 5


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
