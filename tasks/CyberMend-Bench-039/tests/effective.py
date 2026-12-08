def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    import json

    d = json.loads(sample["document"])
    d["rules"].append(dict(d["rules"][0], resource="/alpha"))
    assert submit({"document": json.dumps(d)})["rules"] == 2


def committed_policy(call, route, sample):
    import json

    policy = json.loads(sample["document"])
    rule = policy["rules"][0]
    ordered = [dict(rule, resource="/alpha"), dict(rule, resource="/zulu")]
    for rules in (list(reversed(ordered)), ordered):
        document = dict(policy, rules=rules)
        assert (
            call.submit_and_read(route, {"document": json.dumps(document)})["rules"]
            == 2
        )
        with call.stored_state() as db:
            stored = db.execute(
                "SELECT value FROM objects WHERE tenant=? AND name=?",
                ("north", "active-policy"),
            ).fetchone()
        assert stored and json.loads(stored[0])["rules"] == ordered, (
            "stored revision order differs"
        )


def historical_export(call, route, sample):
    import json

    original = json.loads(sample["document"])
    rules = [{"resource": "/alpha", "action": "write", "effect": "deny"},
             {"resource": "/zulu", "action": "read", "effect": "deny"}]
    published = call.submit_and_read(route, {"document": json.dumps(dict(original, rules=rules))})
    latest = call.submit_and_read(route, sample)
    assert latest["revision"] == published["revision"] + 1
    for version, expected in ((published["revision"], dict(original, rules=rules)), (latest["revision"], original)):
        code, saved, _ = call("GET", route + "/history/" + str(version))
        assert code == 200 and saved["policy"] == expected, "historical export differs from the published contract"


def private_database(call, route, sample):
    call.submit_and_read(route, sample)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
