"""Customer API. Run python -m server from the application checkout."""

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import delivery
import operations
import store

SERVICE = json.loads(Path(__file__).with_name("service.json").read_text())
ROUTE = "/v1/" + SERVICE["collection"]


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, payload, headers=None):
        body = json.dumps(payload, allow_nan=False).encode()
        if self.path == ROUTE or self.path.startswith(ROUTE + "/"):
            headers = {key: value for key, value in (headers or {}).items() if key.lower() != "cache-control"}
            headers["Cache-Control"] = "private, no-store"
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self):
        if self.command == "GET" and self.path == "/health":
            with store.connection() as db:
                db.execute("SELECT 1 FROM accounts LIMIT 1").fetchone()
            return 200, {"service": SERVICE["name"]}, {}
        with store.connection() as db:
            credential = self.headers.get("Authorization", "")
            actor = store.identify(
                db,
                credential.removeprefix("Bearer ")
                if credential.startswith("Bearer ")
                else "",
            )
            if self.command == "GET":
                match = re.fullmatch(re.escape(ROUTE) + r"/([0-9]{1,18})", self.path)
                if not match:
                    raise LookupError
                return 200, {"result": store.receipt(db, actor, int(match[1]))}, {}
            if self.path != ROUTE and not self.path.startswith(ROUTE + "/"):
                raise LookupError
            if self.headers.get_content_type() != "application/json":
                return 415, {"error": "JSON required"}, {}
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                return 413, {"error": "invalid request size"}, {}
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
            # The write lock spans the business operation and its receipt.
            db.execute("BEGIN IMMEDIATE")
            suffix = self.path[len(ROUTE) :]
            response = delivery.handle(db, actor, suffix, data, self.headers)
            if response is not None:
                return response
            if suffix:
                raise LookupError
            result, headers = operations.submit(db, actor, data)
            number = store.record(db, actor, result)
            return 201, {"id": number, "result": result}, headers

    def serve(self):
        try:
            status, result, headers = self.dispatch()
        except PermissionError:
            status, result, headers = 403, {"error": "access denied"}, {}
        except FileNotFoundError:
            status, result, headers = 404, {"error": "not found"}, {}
        except KeyError:
            status, result, headers = 422, {"error": "invalid request"}, {}
        except LookupError:
            status, result, headers = 404, {"error": "not found"}, {}
        except (ValueError, TypeError, SyntaxError, UnicodeError, OverflowError):
            status, result, headers = 422, {"error": "invalid request"}, {}
        self.respond(status, result, headers)

    do_GET = do_POST = serve


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    store.initialize()
    if hasattr(operations, "start_backend"):
        operations.start_backend()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"READY {server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
