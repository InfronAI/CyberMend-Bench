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


def private_database(call, route, sample):
    call.submit_and_read(route, sample)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
