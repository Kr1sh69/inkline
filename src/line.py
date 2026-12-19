"""A one-second clock drives the simulation independently of the HMI."""
from collections import deque
from dataclasses import asdict
from datetime import datetime, timezone
from enum import Enum
from random import Random

from src.stations import Disc, FinalInspection, LIMITS, MeasuringStation, Quality


class Mode(str, Enum):
    STOPPED = "Stopped"
    RUNNING = "Running"
    FAULT = "Fault"
    COMPLETE = "Complete"


E10 = {
    Mode.STOPPED: "Standby", Mode.COMPLETE: "Standby",
    Mode.RUNNING: "Productive", Mode.FAULT: "Unscheduled Downtime",
}
CAPACITY = 2
IDEAL_CYCLE = 2  # CNC occupies two ticks. All other operations need one.


class Line:
    def __init__(self, seed=None, target=5, defect_rate=0.04):
        if not 0 <= defect_rate <= 1:
            raise ValueError("Defect probability must be between zero and one.")
        self.rng = Random(seed)
        self.rate = defect_rate
        self.order = 0
        self.serial = 0
        self.temp = 22.0
        self.new_order(target)

    def new_order(self, target):
        if type(target) is not int or not 1 <= target <= 1000:
            raise ValueError("Choose a whole number from 1 to 1000.")
        self.order += 1
        self.target = target
        self.mode = Mode.STOPPED
        self.fault = ""
        self.started = self.force = False
        self.good = self.bad = self.elapsed = self.running = self.downtime = 0
        self.cancelled = []
        self.history = []
        self.last_reject = None
        self.stations = [MeasuringStation(i) for i in range(3)] + [FinalInspection(3)]
        self.queue = deque()
        self.cnc = self.grind = self.inspect = None
        self.activity = [None] * 4

    def command(self, action, target=None):
        if action == "new" and self.mode == Mode.COMPLETE:
            self.new_order(target)
        elif action == "reset" and self.mode != Mode.COMPLETE:
            self.cancelled.extend(d.serial for d in self.in_process())
            self.queue.clear()
            self.cnc = self.grind = self.inspect = None
            self.activity = [None] * 4
            self.mode, self.fault, self.force = Mode.STOPPED, "", False
        elif self.mode == Mode.FAULT:
            raise ValueError("Reset the transfer jam before restarting.")
        elif action == "start" and self.mode == Mode.STOPPED:
            if not self.started and target is not None:
                if type(target) is not int or not 1 <= target <= 1000:
                    raise ValueError("Invalid production target.")
                self.target = target
            self.started = True
            self.mode = Mode.RUNNING
        elif action == "stop" and self.mode == Mode.RUNNING:
            self.mode = Mode.STOPPED
        elif action == "jam" and self.mode == Mode.RUNNING:
            self.mode = Mode.FAULT
            self.fault = "Transfer jam. Reset to clear unfinished discs. Finished totals stay."
        elif action == "reject" and self.mode == Mode.RUNNING and not self.force:
            self.force = True
        else:
            raise ValueError("Command unavailable in the current state.")

    def in_process(self):
        return list(self.queue) + [d for d in (self.cnc, self.grind, self.inspect) if d]

    def measure(self, index, disc):
        station = self.stations[index]
        value = station.sample(self.rng, self.rate, self.force)
        self.force = False
        station.process(disc, value)
        self.activity[index] = {"id": disc.serial, "value": value,
                                "failed": bool(station.limit.inspect(value))}

    def finish(self, disc):
        self.measure(3, disc)
        if disc.quality == Quality.ACCEPTED:
            self.good += 1
        else:
            self.bad += 1
        self.history.append({
            "order": self.order, "id": disc.serial, "values": list(disc.values),
            "result": disc.quality.value, "reason": " / ".join(disc.reasons),
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        if disc.quality == Quality.REJECTED:
            self.last_reject = {"id": disc.serial, "reason": self.history[-1]["reason"]}

    def tick(self):
        heating = self.mode == Mode.RUNNING
        self.temp = round(self.temp + ((38 if heating else 22) - self.temp) * 0.12, 1)
        if not self.started or self.mode == Mode.COMPLETE:
            return
        self.elapsed += 1
        if self.mode == Mode.FAULT:
            self.downtime += 1
        if not heating:
            return
        self.running += 1
        self.activity = [None] * 4

        # Downstream first: a disc cannot jump two stages in one tick.
        if self.inspect:
            self.finish(self.inspect)
            self.inspect = None
        if self.grind:
            self.measure(2, self.grind)
            self.inspect, self.grind = self.grind, None
        if self.cnc:
            self.measure(1, self.cnc)
            self.grind, self.cnc = self.cnc, None
        elif self.queue:
            self.cnc = self.queue.popleft()
            self.activity[1] = {"id": self.cnc.serial, "value": None, "failed": False}

        # Reserve a target slot for every unfinished disc. Replace rejects only.
        if len(self.queue) < CAPACITY and self.good + len(self.in_process()) < self.target:
            self.serial += 1
            blank = Disc(self.serial)
            self.measure(0, blank)
            self.queue.append(blank)
        if self.good == self.target:
            self.mode = Mode.COMPLETE
            self.force = False

    def snapshot(self):
        total = self.good + self.bad
        availability = self.running / self.elapsed if self.elapsed else 0.0
        performance = IDEAL_CYCLE * total / self.running if self.running else 0.0
        quality = self.good / total if total else 0.0
        recent = self.history[-10:][::-1]
        return {
            "mode": self.mode.value, "e10": E10[self.mode], "fault": self.fault,
            "started": self.started, "force": self.force, "temp": self.temp,
            "order": self.order, "target": self.target, "good": self.good, "bad": self.bad,
            "queue": [d.serial for d in self.queue], "capacity": CAPACITY,
            "wip": len(self.in_process()), "cancelled": list(self.cancelled),
            "elapsed": self.elapsed, "running": self.running, "downtime": self.downtime,
            "availability": round(100 * availability, 1),
            "performance": round(100 * performance, 1),
            "quality": round(100 * quality, 1),
            "oee": round(100 * availability * performance * quality, 1),
            "alarm": sum(bool(item["reason"]) for item in recent) >= 3,
            "activity": [a.copy() if a else None for a in self.activity],
            "stations": [dict(asdict(s.limit), processed=s.processed,
                              failures=s.failures) for s in self.stations],
            "history": recent, "last_reject": self.last_reject,
        }

    def run(self, max_ticks=10000):
        """Bounded batch experiment. A permanently defective line must terminate."""
        self.command("start")
        for _ in range(max_ticks):
            self.tick()
            if self.mode == Mode.COMPLETE:
                return self.snapshot()
        raise TimeoutError("Target not met within the tick budget.")


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description="Run a reproducible brake disc order.")
    parser.add_argument("--target", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rate", type=float, default=0.04)
    parser.add_argument("--max-ticks", type=int, default=10000)
    args = parser.parse_args()
    try:
        line = Line(args.seed, args.target, args.rate)
        report = line.run(args.max_ticks)
    except (ValueError, TimeoutError) as problem:
        parser.error(str(problem))
    print(json.dumps(report, indent=2))
