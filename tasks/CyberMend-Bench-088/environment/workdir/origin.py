"""Loopback catalog origin behind the request gateway."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class Origin(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/catalog":
            self.send_error(404)
            return
        payload = json.dumps(
            {
                "catalog": "monthly",
                "language": self.headers.get("Accept-Language", "en"),
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def start():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Origin)
    Thread(target=server.serve_forever, daemon=True).start()
    return server
