def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    p = dict(sample, account="alex")
    r = submit(p)
    assert r == {"version": 2, "account": "alex"}


def rotation(call, route, sample):
    import json

    salts = []
    for password in ("Spring sky over meadow!", "Summer sun over orchard!"):
        result = call.submit_and_read(route, {"account": "rowan", "password": password})
        assert result == {"account": "rowan", "version": 2}
        with call.stored_state() as db:
            row = db.execute(
                "SELECT value FROM objects WHERE tenant=? AND name=?",
                ("north", "credential:rowan"),
            ).fetchone()
        assert row is not None, "rotation did not commit"
        record = json.loads(row[0])
        assert record["version"] == 2 and record["salt"], "missing record metadata"
        salts.append(record["salt"])
    assert salts[0] != salts[1], "rotation reused the stored salt"
