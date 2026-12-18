"""Local HMI server. Run with Python 3.10+."""
import json
import os
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen, Request
from line import Line

ROOT = Path(__file__).parent / "web"
URL = os.getenv("INFLUX_URL", "http://127.0.0.1:8086")
machine = Line()
lock = threading.Lock()
status = "Connecting"


def write_sample(s):
    global status
    try:
        if status != "Connected":
            with urlopen(URL+"/query", b"q=CREATE+DATABASE+discline", timeout=1) as r:
                if "error" in json.load(r)["results"][0]:
                    raise OSError("Database initialization failed")
        state = ["Stopped", "Running", "Fault"].index(s["mode"])
        fields = (f'temperature={s["temp"]},accepted={s["good"]}i,rejected={s["bad"]}i,'
                  f'state={state}i,stage={s["stage"]+1}i')
        data = "line " + fields
        if s["history"]:
            last = s["history"][0]
            data += f',last_id={last["id"]}i,last_reason="{last["reason"]}"'
            data += "," + ",".join(f"{key}={value}" for key,value in zip(("blank_mass","diameter","thickness","runout"),last["values"]))
        with urlopen(Request(URL+"/write?db=discline", data.encode()), timeout=1):
            status = "Connected"
    except (OSError, ValueError, KeyError, IndexError):
        status = "Offline"


def run():
    while True:
        start = time.monotonic()
        with lock:
            machine.tick()
            state = machine.snapshot()
        write_sample(state)
        time.sleep(max(.1, 1-(time.monotonic()-start)))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def state(self, code=200, error=""):
        payload = json.dumps(dict(machine.snapshot(), db=status, error=error)).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/api/state":
            with lock:
                self.state()
        else:
            super().do_GET()

    def do_POST(self):
        if self.headers.get("X-DiscLine") != "control" or not self.path.startswith("/api/"):
            return self.send_error(403)
        with lock:
            try:
                machine.command(self.path[5:])
                self.state()
            except ValueError as exc:
                self.state(409, str(exc))


if __name__ == "__main__":
    threading.Thread(target=run, daemon=True).start()
    ThreadingHTTPServer((os.getenv("BIND", "127.0.0.1"), 8000), Handler).serve_forever()
