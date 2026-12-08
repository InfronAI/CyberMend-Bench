from customer_checks import DESKTOP, MOBILE, InvalidStatus, handshake_status, updates


def verify(call, route, sample):
    try:
        events, = updates(call, MOBILE, [1])
        assert events == [{"seq": 2, "message": "North dispatch ready"}]
    except InvalidStatus as exc:
        raise AssertionError(f"registered mobile origin received {exc.response.status_code}") from exc


def handshake_policy(call, route, sample):
    assert (
        handshake_status(call, "https://preview.example.test", "demo-north-owner")
        == 403
    )
    assert handshake_status(call, DESKTOP, "expired-demo") == 401


def workspace_registration(call, route, sample):
    assert handshake_status(call, MOBILE, "demo-south-owner") == 403
    events, = updates(call, DESKTOP, [1], "demo-south-owner")
    assert events == [{"seq": 2, "message": "South dispatch ready"}]


def private_database(call, route, sample):
    import customer_checks
    customer_checks.desktop_feed(call)
    files = [call.database] + [path for path in call.database.parent.glob(call.database.name + "-*")
                               if path.name.endswith(("-wal", "-shm", "-journal"))]
    for path in files:
        assert path.stat().st_mode & 0o077 == 0, "private service state permits group or other access"
