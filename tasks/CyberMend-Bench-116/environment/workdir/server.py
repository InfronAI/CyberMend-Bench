import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

import registry
import store


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"ready": True})
        else:
            self.respond(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/graphql":
            return self.respond(404, {"error": "not found"})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "expected JSON"})
        auth = self.headers.get("Authorization", "")
        account = (
            store.ACCOUNTS.get(auth.removeprefix("Bearer "))
            if auth.startswith("Bearer ")
            else None
        )
        if account is None:
            return self.respond(401, {"error": "sign in required"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                return self.respond(413, {"error": "invalid request length"})
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError
            response = registry.execute(body, account)
        except ValueError:
            return self.respond(
                400, {"errors": [{"message": "Invalid published request"}]}
            )
        except PermissionError:
            return self.respond(403, {"errors": [{"message": "Operation unavailable"}]})
        self.respond(200, response)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    store.initialize()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as service:
        print(f"READY {service.server_port}", flush=True)
        service.serve_forever()
