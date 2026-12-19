"""InfluxDB 2 line protocol. Only completed discs produce inspection points."""
import os
from pathlib import Path
from urllib.request import Request, urlopen


def quote(text):
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def points(state, completed):
    fields = {
        "temperature": state["temp"], "parts_total": state["good"] + state["bad"],
        "accepted": state["good"], "rejected": state["bad"], "state": state["e10"],
        "order": state["order"], "target": state["target"], "queue": len(state["queue"]),
        "wip": state["wip"], "oee": state["oee"], "quality": state["quality"],
        "availability": state["availability"], "performance": state["performance"],
        "downtime": state["downtime"], "alarm": state["alarm"],
    }
    def encode(v):
        if isinstance(v, str):
            return quote(v)
        if type(v) is int:
            return f"{v}i"
        return str(v).lower()
    rows = ["machine,line=A " + ",".join(f"{k}={encode(v)}" for k, v in fields.items())]
    if completed:
        item = state["history"][0]
        names = ("blank_mass", "diameter", "thickness", "runout")
        readings = ",".join(f"{k}={v}" for k, v in zip(names, item["values"]))
        rows.append(f'inspection,line=A serial={item["id"]}i,order={item["order"]}i,'
                    f'result={quote(item["result"])},reason={quote(item["reason"])},{readings}')
    return "\n".join(rows)


def send(state, completed):
    url = os.getenv("INFLUX_URL", "http://127.0.0.1:8086")
    try:
        token = Path(os.getenv("TOKEN_FILE", "/write/token")).read_text().strip()
        request = Request(url + "/api/v2/write?org=lecture&bucket=factory",
                          data=points(state, completed).encode(),
                          headers={"Authorization": "Token " + token,
                                   "Content-Type": "text/plain; charset=utf-8"})
        with urlopen(request, timeout=1) as response:
            return "Connected" if response.status == 204 else "Offline"
    except OSError:
        return "Offline"
