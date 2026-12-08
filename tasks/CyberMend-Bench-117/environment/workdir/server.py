import argparse
import asyncio
from http import HTTPStatus
from http.cookies import SimpleCookie, CookieError
import json
import ssl
from pathlib import Path

import dependencies
from websockets.asyncio.server import serve
from policy import accepts_origin
import rooms

CONFIG = json.loads(Path(__file__).with_name("browsers.json").read_text())


def workspace(headers):
    values = headers.get_all("Cookie")
    if len(values) != 1:
        return None
    cookie = SimpleCookie()
    try:
        cookie.load(values[0])
    except CookieError:
        return None
    session = cookie.get("session")
    return rooms.SESSIONS.get(session.value) if session else None


def handshake(connection, request):
    if request.path == "/health":
        return connection.respond(HTTPStatus.OK, "ready\n")
    if request.path != "/rooms":
        return connection.respond(HTTPStatus.NOT_FOUND, "Unknown path\n")
    if not accepts_origin(request.headers.get_all("Origin"), CONFIG["registered"]):
        return connection.respond(HTTPStatus.FORBIDDEN, "Origin unavailable\n")
    tenant = workspace(request.headers)
    if tenant is None:
        return connection.respond(HTTPStatus.UNAUTHORIZED, "Sign in required\n")
    if request.headers["Origin"] not in CONFIG["workspace_origins"].get(tenant, []):
        return connection.respond(HTTPStatus.FORBIDDEN, "Workspace client is unavailable\n")
    return None


async def handle(connection):
    tenant = workspace(connection.request.headers)
    async for frame in connection:
        try:
            if not isinstance(frame, str):
                raise ValueError
            request = json.loads(frame)
            if not isinstance(request, dict) or request.get("type") != "subscribe":
                raise ValueError
            room = request.get("room")
            events = await asyncio.to_thread(rooms.updates, tenant, room, request.get("after", 0))
            response = {"type": "updates", "room": room, "events": events}
        except ValueError:
            response = {"type": "error", "message": "Invalid room subscription"}
        await connection.send(json.dumps(response))


async def main(port):
    rooms.initialize()
    tls_files = Path(__file__).with_name("tls")
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(tls_files / "server.pem", tls_files / "loopback-fixture.key")
    async with serve(
        handle,
        "127.0.0.1",
        port,
        ssl=tls,
        process_request=handshake,
        subprotocols=[CONFIG["subprotocol"]],
        compression=None,
        max_size=8192,
        open_timeout=10,
        close_timeout=2,
    ) as service:
        print(f"READY {service.sockets[0].getsockname()[1]}", flush=True)
        await service.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    asyncio.run(main(parser.parse_args().port))
