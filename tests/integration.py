"""Run on an isolated fresh stack. Test actual Flux reads through Grafana."""
import json
import time
from urllib.request import Request, urlopen


def get(path, act=False, payload=None):
    data = json.dumps(payload).encode() if payload is not None else (b"" if act else None)
    req = Request("http://127.0.0.1:" + path, data=data,
                  headers={"X-DiscLine": "control", "Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return json.load(response)


def wait_for(check):
    for _ in range(90):
        try:
            if check():
                return
        except (OSError, KeyError, ValueError, IndexError):
            pass
        time.sleep(1)
    raise RuntimeError("Integration check timed out")


def read_panel(panel):
    query = dict(panel["targets"][0], intervalMs=1000, maxDataPoints=300)
    body = {"from": "now-5m", "to": "now", "queries": [query]}
    result = get("3000/api/ds/query", payload=body)["results"]["A"]
    assert not result.get("error"), result
    values = result["frames"][0]["data"]["values"][1]
    assert values, panel["title"]
    return values


def state():
    return get("8000/api/state")


wait_for(lambda: state()["db"] == "Connected")
wait_for(lambda: len(get("3000/api/dashboards/uid/discline")["dashboard"]["panels"]) == 12)
get("8000/api/start", payload={"target": 10})
get("8000/api/reject", True)
wait_for(lambda: state()["bad"] > 0)
get("8000/api/jam", True)
assert state()["e10"] == "Unscheduled Downtime"
wait_for(lambda: state()["downtime"] >= 2)
get("8000/api/reset", True)
assert state()["bad"] >= 1 and state()["wip"] == 0
time.sleep(1.2)  # Allow a post-reset standby sample to reach InfluxDB.
panels = get("3000/api/dashboards/uid/discline")["dashboard"]["panels"]
for panel in panels:
    values = read_panel(panel)
    if panel["type"] == "state-timeline":
        assert {"Productive", "Unscheduled Downtime", "Standby"} <= set(values), values
    else:
        assert isinstance(values[-1], (int, float))
    if panel["title"] == "Rejected":
        assert values[-1] > 0
    print(panel["title"], "OK")
print("HMI, fault recovery, InfluxDB 2 and 12 Grafana Flux queries passed")
