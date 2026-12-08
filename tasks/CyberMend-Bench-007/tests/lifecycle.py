def verify(call, route, payload, receipt):
    h = {"Idempotency-Key": "customer-retry"}
    code, first, _ = call("POST", route, payload, extra_headers=h)
    assert code == 201
    code, again, _ = call("POST", route, payload, extra_headers=h)
    assert code == 200 and again == first
    code, _, _ = call("POST", route, dict(payload, extra_reference=1), extra_headers=h)
    assert code == 409
