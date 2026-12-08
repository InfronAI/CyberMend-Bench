def verify(call, route, payload, receipt):
    code, _, _ = call("POST", route + "/batch", {"items": [payload, None]})
    assert code == 422
    code, batch, _ = call("POST", route + "/batch", {"items": [payload, payload]})
    assert code == 201 and batch["receipts"] == [receipt["id"] + 1, receipt["id"] + 2]
    assert all(call("GET", route + "/" + str(i))[0] == 200 for i in batch["receipts"])
