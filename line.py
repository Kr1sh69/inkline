"""One marker on a serial four-station line. All units and limits are simulated."""
import random
from datetime import datetime, timezone

STATIONS = [
    ("Barrel", "Bore", "mm", 9.8, 10.2),
    ("Reservoir", "Fill", "mL", 3.8, 4.2),
    ("Felt tip", "Depth", "mm", 5.7, 6.3),
    ("Cap", "Force", "N", 8, 12),
]


def inspect_part(index, value):
    name, metric, unit, low, high = STATIONS[index]
    if low <= value <= high:
        return ""
    return f"{name} · {metric} {value:g} {unit} outside {low:g}–{high:g} {unit}"


class Line:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.mode = "Stopped"
        self.fault = ""
        self.good = self.bad = self.stage = 0
        self.values = []
        self.history = []
        self.force = False
        self.temp = 22.0

    def command(self, action):
        if action == "reset":
            self.mode, self.fault, self.force = "Stopped", "", False
            self.stage, self.values = 0, []
        elif self.fault:
            raise ValueError("Reset the fault first")
        elif action == "start":
            self.mode = "Running"
        elif action == "stop":
            self.mode = "Stopped"
        elif action == "jam" and self.mode == "Running":
            self.mode, self.fault = "Fault", "Feeder jam. Reset to clear the station."
        elif action == "reject" and self.mode == "Running":
            self.force = True
        else:
            raise ValueError("Command unavailable")

    def tick(self):
        target = 38 if self.mode == "Running" else 22
        self.temp = round(self.temp + (target-self.temp)*0.12 + self.rng.uniform(-.3,.3), 1)
        if self.mode != "Running":
            return
        _, _, _, low, high = STATIONS[self.stage]
        value = self.rng.uniform(low, high)
        if self.force or self.rng.random() < .04:
            value = high + (high-low)*.25
        self.force = False
        self.values.append(round(value, 2))
        self.stage += 1
        if self.stage == len(STATIONS):
            reasons = [inspect_part(i, v) for i, v in enumerate(self.values)]
            reason = " / ".join(filter(None, reasons))
            self.bad += int(bool(reason))
            self.good += int(not reason)
            self.history.insert(0, dict(id=self.good+self.bad, reason=reason,
                                        values=self.values, time=datetime.now(timezone.utc).strftime("%H:%M:%S")))
            self.history = self.history[:100]
            self.stage, self.values = 0, []

    def snapshot(self):
        return dict(mode=self.mode, fault=self.fault, good=self.good, bad=self.bad,
                    stage=self.stage, values=self.values, history=self.history[:10],
                    temp=self.temp, force=self.force, stations=STATIONS)
