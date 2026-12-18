"""Run only on a fresh, isolated test stack. Starts a cycle and injects a defect."""
import json
import time
from urllib.request import Request, urlopen


def get(path, act=False):
    req = Request("http://127.0.0.1:"+path, data=b"" if act else None,
                  headers={"X-DiscLine": "control"})
    with urlopen(req, timeout=3) as response:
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


wait_for(lambda: get("8000/api/state")["db"] == "Connected")
get("8000/api/start", True)
get("8000/api/reject", True)
wait_for(lambda: get("8000/api/state")["bad"] > 0)
get("8000/api/stop", True)
wait_for(lambda: len(get("3000/api/dashboards/uid/discline")["dashboard"]["panels"]) == 9)
url = "3000/api/datasources/proxy/uid/discdb/query?db=discline&q=SELECT%20last(rejected)%20FROM%20line"
wait_for(lambda: get(url)["results"][0]["series"][0]["values"][0][1] > 0)
for field in ("blank_mass","diameter","thickness","runout"):
    metric = f"3000/api/datasources/proxy/uid/discdb/query?db=discline&q=SELECT%20last({field})%20FROM%20line"
    wait_for(lambda: isinstance(get(metric)["results"][0]["series"][0]["values"][0][1], (int,float)))
print("HMI, rejection, storage and all four quality queries passed")
