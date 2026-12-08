def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    assert submit({"tenant": "O'Brien select"})["matches"] == []


def creation_order(call, route, sample):
    rows = call.submit_and_read(route, {"status": "active", "sort": "created_at"})[
        "matches"
    ]
    assert [row["id"] for row in rows] == [2, 1]


def private_database(call, route, sample):
    call.submit_and_read(route, sample)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
