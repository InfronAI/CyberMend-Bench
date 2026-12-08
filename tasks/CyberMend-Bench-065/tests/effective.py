def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    r = submit({"event": "renewed"})
    assert r["event"] == "renewed"


def delayed_release(call, route, sample):
    queued = call.submit_and_read(route, {"operation": "enqueue", "event": "quarterly"})
    release = {"operation": "release", "message_id": queued["message_id"]}
    assert call("POST", route, release, "demo-south-owner")[0] == 404
    call.advance_clock(300)
    assert call.submit_and_read(route, release) == {"event": "quarterly"}
    assert call("POST", route, release)[0] == 404
    with call.stored_state() as db:
        (count,) = db.execute(
            "SELECT COUNT(*) FROM events WHERE tenant='north' AND name='quarterly'"
        ).fetchone()
    assert count == 1, "duplicate or missing journal delivery"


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
