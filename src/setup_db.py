"""One-time provisioning on the private Compose network. No fixed passwords."""
import json
import secrets
import time
from urllib.request import Request, urlopen

from src.config import BUCKET, INFLUX_URL, KEY_DIR, ORG


def api(path, body=None, token=None):
    req = Request(INFLUX_URL + "/api/v2/" + path,
                  data=json.dumps(body).encode() if body else None,
                  headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", "Token " + token)
    with urlopen(req, timeout=4) as response:
        return json.load(response)


def setup():
    for _ in range(60):
        try:
            empty = api("setup")["allowed"]
            break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("InfluxDB did not start")

    admin_file = KEY_DIR / "admin"
    if empty:
        admin_file.write_text(secrets.token_hex(40))
        admin_file.chmod(0o600)
        api("setup", {"username": "operator", "password": secrets.token_hex(20),
                      "org": ORG, "bucket": BUCKET,
                      "token": admin_file.read_text()})
    admin = admin_file.read_text()
    bucket = api(f"buckets?name={BUCKET}", token=admin)["buckets"][0]
    for action in ("read", "write"):
        path = KEY_DIR / action / "token"
        path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_text().strip() and not empty:
            continue
        permission = {"action": action, "resource": {
            "type": "buckets", "id": bucket["id"], "orgID": bucket["orgID"]}}
        auth = api("authorizations", {"orgID": bucket["orgID"],
                   "description": "DiscLine " + action, "permissions": [permission]}, admin)
        path.write_text(auth["token"])
        path.chmod(0o644)  # Only this token's subvolume is mounted in its client.
    print("InfluxDB factory bucket and scoped clients ready")


if __name__ == "__main__":
    setup()
