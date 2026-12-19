"""Local JSON API. Python owns production decisions, the HMI renders snapshots."""
import json
import os
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from line import Line
from producer import send

ROOT = Path(__file__).parent / "web"
machine = Line()
lock = threading.Lock()
status = "Connecting"


def run():
    global status
    while True:
        start = time.monotonic()
        with lock:
            previous = len(machine.history)
            machine.tick()
            completed = len(machine.history) > previous
            state = machine.snapshot()
        status = send(state, completed)
        time.sleep(max(0.05, 1 - (time.monotonic() - start)))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def state(self, code=200, error="", export=False):
        data = dict(machine.snapshot(), db=status, error=error)
        if export:
            data["history"] = machine.history
        payload = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path in ("/api/state", "/api/order"):
            with lock:
                self.state(export=self.path == "/api/order")
        else:
            super().do_GET()

    def do_POST(self):
        if self.headers.get("X-DiscLine") != "control" or not self.path.startswith("/api/"):
            return self.send_error(403)
        with lock:
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 <= size <= 128:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(size)) if size else {}
                if not isinstance(body, dict):
                    raise ValueError("Expected a JSON object")
                machine.command(self.path[5:], body.get("target"))
                self.state()
            except ValueError as exc:
                self.state(409, str(exc))


if __name__ == "__main__":
    threading.Thread(target=run, daemon=True).start()
    ThreadingHTTPServer((os.getenv("BIND", "127.0.0.1"), 8000), Handler).serve_forever()
