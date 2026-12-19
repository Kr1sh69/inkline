"""Local JSON API. Python owns production decisions and the line clock."""
import json
import os
from pathlib import Path
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from src.db_logger import InfluxLogger, control_point
from src.line import Line

PAGES = Path(__file__).resolve().parents[1] / "docs"
ASSETS = {"/": ("demo.html", "text/html"), "/index.html": ("demo.html", "text/html"),
          "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript")}
machine = Line()
lock = threading.Lock()
logger = InfluxLogger()
database = logger.snapshot()
events = []


def run():
    global database
    while True:
        start = time.monotonic()
        with lock:
            previous = len(machine.history)
            machine.tick()
            completed = len(machine.history) > previous
            state = machine.snapshot()
            batch = events.copy()
            events.clear()
        # Neither the UI nor the controller holds the machine lock during a write.
        logger.write(state, completed, batch)
        with lock:
            database = logger.snapshot()
        time.sleep(max(0.05, 1 - (time.monotonic() - start)))


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, payload, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def state(self, code=200, error="", export=False):
        with lock:
            data = dict(machine.snapshot(), error=error, **database)
            if export:
                data["history"] = machine.history.copy()
        self.respond(code, json.dumps(data).encode())

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/api/state", "/api/order"):
            self.state(export=path == "/api/order")
        elif path == "/mode.js":
            # The same public page becomes a client of this Python service locally.
            self.respond(200, b"const demo = false;", "text/javascript")
        elif path in ASSETS:
            filename, mime = ASSETS[path]
            self.respond(200, (PAGES / filename).read_bytes(), mime)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.headers.get("X-DiscLine") != "control" or not self.path.startswith("/api/"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 <= size <= 128:
                raise ValueError("Invalid request size")
            body = json.loads(self.rfile.read(size)) if size else {}
            if not isinstance(body, dict):
                raise ValueError("Expected a JSON object")
            action = self.path[5:]
            with lock:
                machine.command(action, body.get("target"))
                events.append(control_point(action, machine, time.time_ns()))
        except ValueError as exc:
            self.state(409, str(exc))
        else:
            self.state()


if __name__ == "__main__":
    server = ThreadingHTTPServer((os.getenv("BIND", "127.0.0.1"), 8000), Handler)
    threading.Thread(target=run, daemon=True).start()
    server.serve_forever()
