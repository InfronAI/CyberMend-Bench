def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    assert submit({"username": "O'Brien select"})["matches"] == []


def query_shape(call, route, sample):
    first = {"username": "member", "status": "active"}
    second = {"status": "active", "username": "member"}
    expected = {"matches": [{"id": 1, "role": "viewer"}]}
    assert call.submit_and_read(route, first) == expected
    assert call.submit_and_read(route, second) == expected
    with call.stored_state() as db:
        shapes = db.execute(
            "SELECT detail FROM events WHERE tenant=? AND name=?",
            ("north", "query-shape"),
        ).fetchall()
    assert len(shapes) == 2 and shapes[0] == shapes[1], (
        "searches used different query shapes"
    )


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
