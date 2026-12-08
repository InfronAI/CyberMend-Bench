def verify(call, route, payload, receipt):
    code, item, _ = call("POST", route + "/drafts", payload)
    assert code == 202
    approve = route + "/drafts/" + str(item["draft"]) + "/approve"
    assert call("POST", approve, {}, "demo-north-viewer")[0] == 403
    assert call("POST", approve, {}, "demo-south-owner")[0] == 404
    code, done, _ = call("POST", approve, {})
    assert (
        code == 200
        and done["state"] == "approved"
        and call("POST", approve, {})[1] == done
    )
