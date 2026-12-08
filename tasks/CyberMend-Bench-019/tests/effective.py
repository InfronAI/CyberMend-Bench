def verify(call, route, sample):
    def submit(data, credential="demo-north-owner"):
        code, receipt, _ = call("POST", route, data, credential)
        assert code == 201, f"business request returned {code}"
        location = route + "/" + str(receipt["id"])
        status, document, _ = call("GET", location, credential=credential)
        assert status == 200 and document["result"] == receipt["result"]
        return document["result"]

    plan = submit(dict(sample, compression="xz", source="release"))["plan"]
    assert (
        plan["shell"] is False
        and plan["argv"][-1] == "release"
        and plan["env"]["LANG"] == "C.UTF-8"
    )


def archive_plan(call, route, sample):
    plan = call.submit_and_read(
        route, {"project": "bulletin", "source": "public", "compression": "xz"}
    )["plan"]
    assert plan["argv"] == ["tar", "-cJf", "/tmp/bulletin.txz", "public"]
    assert plan["cwd"] == "/srv/projects/bulletin" and plan["shell"] is False


def private_database(call, route, sample):
    call.submit_and_read(route, sample)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
