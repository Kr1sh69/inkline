"""InfluxDB 2 line protocol. Only completed discs produce inspection points."""
from urllib.request import Request, urlopen

from src.config import BUCKET, INFLUX_URL, ORG, TOKEN_FILE


def quote(text):
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def control_point(action, line, timestamp):
    """Preserve brief transitions such as Stop then Start within the same tick."""
    return (f'operator,line=A action={quote(action)},mode={quote(line.mode.value)},'
            f'order={line.order}i,reason={quote(line.fault)} {timestamp}')


def points(state, completed, events=()):
    fields = {
        "mode": state["mode"], "fault": state["fault"],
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
    rows.extend(events)
    return "\n".join(rows)


class InfluxLogger:
    """Count confirmed batches and failed attempts across orders in one session."""

    def __init__(self):
        self.status = "Connecting"
        self.writes = 0
        self.failures = 0

    def write(self, snapshot, completed, events):
        payload = points(snapshot, completed, events).encode()
        try:
            token = TOKEN_FILE.read_text().strip()
            request = Request(
                f"{INFLUX_URL}/api/v2/write?org={ORG}&bucket={BUCKET}&precision=ns",
                data=payload, headers={"Authorization": "Token " + token,
                                       "Content-Type": "text/plain; charset=utf-8"})
            with urlopen(request, timeout=1) as response:
                if response.status != 204:
                    raise OSError("Unconfirmed batch")
        except OSError:
            self.status = "Offline"
            self.failures += 1
        else:
            self.status = "Connected"
            self.writes += 1

    def snapshot(self):
        return {"db": self.status, "writes": self.writes, "failed_writes": self.failures}
