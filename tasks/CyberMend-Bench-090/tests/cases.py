"""Execute the declared unit and customer cases against the submitted tree."""

import contextlib
import http.client
import importlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(os.environ["APP_DIR"])
sys.path.insert(0, str(HERE))
sys.path.append(str(APP))
CONTRACT = json.loads((HERE / "contract.json").read_text())


class CustomerClient:
    def __init__(self, port, database, clock):
        self.port = port
        self.database = database
        self.clock = clock

    def __call__(
        self, method, path, data=None, credential="demo-north-owner", extra_headers=None
    ):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=4)
        try:
            conn.request(
                method,
                path,
                None if data is None else json.dumps(data),
                {
                    "Authorization": "Bearer " + credential,
                    "Content-Type": "application/json",
                    **(extra_headers or {}),
                },
            )
            response = conn.getresponse()
            return (
                response.status,
                json.loads(response.read()),
                dict(response.getheaders()),
            )
        finally:
            conn.close()

    def submit_and_read(self, route, data, credential="demo-north-owner"):
        status, receipt, _ = self("POST", route, data, credential)
        assert status == 201, f"customer submission returned {status}"
        status, saved, _ = self(
            "GET", route + "/" + str(receipt["id"]), credential=credential
        )
        assert status == 200 and saved["result"] == receipt["result"], (
            "receipt mismatch"
        )
        return saved["result"]

    def stored_state(self):
        # Opening a fresh read-only connection exposes only committed service writes.
        connection = sqlite3.connect(self.database.as_uri() + "?mode=ro", uri=True)
        return contextlib.closing(connection)

    def advance_clock(self, seconds):
        current = int(self.clock.read_text())
        update = self.clock.with_suffix(".new")
        update.write_text(str(current + seconds))
        update.replace(self.clock)


@contextlib.contextmanager
def customer_service(*, umask=-1):
    with tempfile.TemporaryDirectory() as directory:
        database = Path(directory) / "store.sqlite"
        clock = Path(directory) / "clock"
        clock.write_text("1770000000")
        child = subprocess.Popen(
            [sys.executable, "-B", "-m", "server", "--port", "0"],
            cwd=APP,
            umask=umask,
            env=dict(
                os.environ,
                SERVICE_DB=str(database),
                SERVICE_EPOCH="1770000000",
                SERVICE_CLOCK_FILE=str(clock),
            ),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        try:
            ready = child.stdout.readline().strip().split()
            assert len(ready) == 2 and ready[0] == "READY", "service did not start"
            yield CustomerClient(int(ready[1]), database, clock)
        finally:
            child.terminate()
            try:
                child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            child.stdout.close()


def customer(name, example):
    with customer_service() as call:
        route = CONTRACT["route"]
        payload = example["request"]
        code, receipt, headers = call("POST", route, payload)
        assert code == 201, f"customer received {code}"
        expected = example["expected"]
        result = receipt["result"]
        assert all(result.get(k) == v for k, v in expected.items()), (expected, result)
        for k, v in example.get("headers", {}).items():
            assert headers.get(k) == v, f"incorrect response header {k}"
        location = route + "/" + str(receipt["id"])
        if name == "receipt":
            code, saved, _ = call("GET", location)
            assert code == 200 and saved["result"] == result, "saved result differs"
        elif name == "ownership":
            code, _, _ = call("GET", location, credential="demo-south-owner")
            assert code == 404, "another account can see this receipt"
        elif name == "lifecycle":
            import lifecycle

            lifecycle.verify(call, route, payload, receipt)
        elif name == "workflow":
            import controls

            controls.workflow(call, route)
        elif name != "submit":
            raise ValueError("unknown customer case")


def run(suite, name):
    if suite == "service_boundary":
        import effective

        with customer_service(umask=0o022 if name == "private_database" else -1) as call:
            check = (
                effective.verify if name == "effective" else getattr(effective, name)
            )
            check(call, CONTRACT["route"], CONTRACT["example"]["request"])
    elif suite == "http" and "protocol" in CONTRACT:
        import customer_checks

        with customer_service() as call:
            getattr(customer_checks, name)(call)
    elif suite == "http":
        customer(name, CONTRACT["example"])
    else:
        controls = importlib.import_module("controls")
        getattr(controls, name)()


if __name__ == "__main__":
    suite, *names = sys.argv[1:]
    with Path(os.environ["CASE_REPORT"]).open("w", buffering=1) as stream:
        for name in names:
            try:
                run(suite, name)
            except Exception as exc:
                outcome = {
                    "status": "fail"
                    if isinstance(exc, (AssertionError, ValueError, PermissionError))
                    else "error",
                    "detail": "".join(
                        traceback.format_exception_only(type(exc), exc)
                    ).strip()[:500],
                }
            else:
                outcome = {"status": "pass"}
            stream.write(json.dumps({"name": name, **outcome}) + "\n")
