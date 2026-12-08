def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    import hashlib

    assert (
        submit(sample)["digest"]
        == hashlib.sha256(sample["artifact"].encode()).hexdigest()
    )


def handbook_channel(call, route, sample):
    import hashlib

    result = call.submit_and_read(
        route, {"channel": "handbook", "artifact": "handbook-v2"}
    )
    assert result == {
        "digest": hashlib.sha256(b"handbook-v2").hexdigest(),
        "state": "approved",
    }


def private_database(call, route, sample):
    call.submit_and_read(route, sample)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
