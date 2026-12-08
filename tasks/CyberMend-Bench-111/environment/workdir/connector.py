"""Negotiate TLS against the service's loopback origin using its test-only CA."""

import socket
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

FIXTURES = Path(__file__).with_name("fixtures")


class Origin(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(204)
        self.end_headers()


def start():
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(FIXTURES / "origin.pem", FIXTURES / "origin-fixture.key")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Origin)
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


def negotiate(context, host, port):
    context.load_verify_locations(cafile=FIXTURES / "ca.pem")
    with socket.create_connection(("127.0.0.1", port), timeout=2) as stream:
        with context.wrap_socket(stream, server_hostname=host) as secure:
            return secure.version()
