def verify(call, route, payload, receipt):
    code, item, _ = call("POST", route + "/jobs", payload)
    assert code == 202 and item["state"] == "queued"
    run = route + "/jobs/" + str(item["job"]) + "/run"
    assert call("POST", run, {}, "demo-south-owner")[0] == 404
    code, done, _ = call("POST", run, {})
    assert (
        code == 200
        and done["state"] == "completed"
        and call("POST", run, {})[1] == done
    )
    assert call("GET", route + "/" + str(done["id"]))[0] == 200
