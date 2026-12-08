def verify(call, route, payload, receipt):
    payload = dict(payload, request_id="second")
    code, preview, _ = call("POST", route + "/preview", payload)
    assert code == 200 and "preview" in preview
    code, next_receipt, _ = call("POST", route, payload)
    assert code == 201 and next_receipt["id"] == receipt["id"] + 1
