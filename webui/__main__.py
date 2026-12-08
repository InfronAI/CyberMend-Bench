import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

from benchkit.runs import JOBS

from .catalog import task_index, task_spec
from .data import jobs, detail, trial_directory, trash_jobs
from .patch import patch

STATIC = Path(__file__).with_name("static")
ASSETS = {"/": ("index.html", "text/html"), "/app.css": ("app.css", "text/css"),
          "/catalog.js": ("catalog.js", "text/javascript"),
          "/leaderboard.js": ("leaderboard.js", "text/javascript"),
          "/patch.js": ("patch.js", "text/javascript"), "/app.js": ("app.js", "text/javascript"),
          "/favicon.svg": ("favicon.svg", "image/svg+xml"), "/favicon.ico": ("favicon.ico", "image/x-icon"),
          "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png")}


class Handler(BaseHTTPRequestHandler):
    history_lock = Lock()

    def do_POST(self):
        if self.path != "/api/jobs/delete":
            self.send_error(404)
            return
        port = self.server.server_port
        host = self.headers.get("Host")
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}") or self.headers.get("Origin") != f"http://{host}":
            self.send_error(403)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024 * 1024:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self.send_error(400)
            return
        try:
            with self.history_lock:
                result = trash_jobs(self.server.jobs_dir, data.get("ids"))
            status = 200
        except ValueError as exc:
            status, result = 409, {"error": str(exc)}
        except OSError:
            status, result = 500, {"error": "Unable to move the run directories. Check write permissions for the trash directory."}
        body = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        try:
            super().log_message(format, *args)
        except OSError:
            # The terminal's log pipe may disappear while the local viewer is still serving.
            pass

    def do_GET(self):
        url = urlsplit(self.path)
        try:
            if url.path in ASSETS:
                filename, content_type = ASSETS[url.path]
                body = (STATIC / filename).read_bytes()
            else:
                if url.path == "/api/jobs":
                    with self.history_lock:
                        data = jobs(self.server.jobs_dir)
                elif url.path == "/api/tasks":
                    data = task_index()
                elif url.path == "/api/task":
                    data = task_spec(parse_qs(url.query)["task"][0])
                elif url.path in ("/api/trial", "/api/patch"):
                    query = parse_qs(url.query)
                    args = self.server.jobs_dir, query["job"][0], query["trial"][0]
                    data = patch(trial_directory(*args)) if url.path == "/api/patch" else detail(*args)
                else:
                    raise FileNotFoundError
                body = json.dumps(data, ensure_ascii=url.path == "/api/patch").encode()
                content_type = "application/json"
        except (FileNotFoundError, KeyError):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type if content_type.startswith("image/") else content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def main():
    parser = argparse.ArgumentParser(description="Browse local Harbor evaluations")
    parser.add_argument("--jobs-dir", type=Path, default=JOBS)
    parser.add_argument("--port", type=int, default=8771)
    args = parser.parse_args()
    if not args.jobs_dir.is_dir():
        parser.error(f"Jobs directory does not exist: {args.jobs_dir}")
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.jobs_dir = args.jobs_dir.resolve()
        print(f"Harbor Web UI  http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
