"""Run DiscLine in a desktop window, optionally with InfluxDB and Grafana."""
import argparse
import json
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen
import webbrowser

from src.config import API, DASHBOARD


def compose(*args):
    subprocess.run(["docker", "compose", *args], cwd=Path(__file__).resolve().parent,
                   check=True)


def ready():
    """Both the machine and Grafana must be reachable before opening the panel."""
    try:
        with urlopen(API + "state", timeout=1) as response:
            if json.load(response)["db"] != "Connected":
                return False
        with urlopen(DASHBOARD + "/api/health", timeout=1) as response:
            return json.load(response)["database"] == "ok"
    except (OSError, KeyError, ValueError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--monitor", action="store_true", help="start Docker and open Grafana")
    mode.add_argument("--down", action="store_true", help="stop Docker and keep saved readings")
    args = parser.parse_args()
    try:
        if args.down:
            compose("down")
            return
        from hmi import launch
        if args.monitor:
            compose("up", "-d")
            for _ in range(90):
                if ready():
                    break
                time.sleep(1)
            else:
                parser.error("Services are still unavailable. Check docker compose logs.")
            print("Dashboard:", DASHBOARD)
            print("When finished, run python simulation.py --down.")
            webbrowser.open(DASHBOARD)
        launch(connected=args.monitor)
    except FileNotFoundError:
        parser.error("Install Docker with Compose v2 or run python simulation.py without flags.")
    except subprocess.CalledProcessError:
        parser.error("Check the Docker engine and run docker compose logs.")
    except ModuleNotFoundError as error:
        if error.name not in ("tkinter", "_tkinter"):
            raise
        parser.error("Install Tkinter for this Python version or run python prod.py --trace.")


if __name__ == "__main__":
    main()
