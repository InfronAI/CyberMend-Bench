import asyncio
import json
import ssl
from pathlib import Path

import client_dependency
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

DESKTOP = "https://desk.example.test"
MOBILE = "https://mobile.example.test"


async def room_session(call, origin, credential, cursors):
    trust = ssl.create_default_context(cafile=str(Path(__file__).with_name("loopback-ca.pem")))
    async with connect(
        f"wss://127.0.0.1:{call.port}/rooms",
        ssl=trust,
        origin=origin,
        additional_headers={"Cookie": "session=" + credential},
        subprotocols=["dispatch.v1"],
        open_timeout=5,
        close_timeout=1,
        proxy=None,
    ) as socket:
        assert socket.subprotocol == "dispatch.v1"
        replies = []
        for cursor in cursors:
            await socket.send(json.dumps({"type": "subscribe", "room": "shift", "after": cursor}))
            frame = json.loads(await asyncio.wait_for(socket.recv(), timeout=4))
            assert frame["type"] == "updates" and frame["room"] == "shift"
            replies.append(frame["events"])
        return replies


def updates(call, origin, cursors, credential="demo-north-owner"):
    return asyncio.run(room_session(call, origin, credential, cursors))


def desktop_feed(call):
    first, subsequent = updates(call, DESKTOP, [0, 2])
    assert first == [
        {"seq": 1, "message": "North handover"},
        {"seq": 2, "message": "North dispatch ready"},
    ]
    assert subsequent == []


def resume(call):
    first, = updates(call, DESKTOP, [0])
    resumed, = updates(call, DESKTOP, [first[0]["seq"]])
    assert first[1:] == resumed


def tenant_room(call):
    events, = updates(call, DESKTOP, [1], "demo-south-owner")
    assert events == [{"seq": 2, "message": "South dispatch ready"}]


def handshake_status(call, origin, credential):
    try:
        updates(call, origin, [], credential)
        return 101
    except InvalidStatus as exc:
        return exc.response.status_code
