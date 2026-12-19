"""The console and animation must agree with the simulated line."""
import unittest

from src.line import Line
from prod import report, run_frames


class TraceTests(unittest.TestCase):
    def test_trace_conserves_discs(self):
        line = Line(seed=42)
        last_seen = {}
        for frame in run_frames(line):
            live = {disc.serial for disc in line.in_process()}
            visible = set(frame.positions)
            if frame.finished:
                self.assertEqual(frame.positions[frame.finished["id"]], "inspect")
                visible.remove(frame.finished["id"])
            self.assertEqual(visible, live)
            for serial, location in frame.positions.items():
                if location in ("cast", "turn", "grind", "inspect"):
                    last_seen.setdefault(serial, []).append(location)
        self.assertEqual(len(last_seen), 7)
        for route in last_seen.values():
            self.assertEqual(route, ["cast", "turn", "turn", "grind", "inspect"])

    def test_replay_measurements(self):
        line = Line(seed=42)
        frames = list(run_frames(line))
        self.assertEqual(len(frames), 18)
        self.assertEqual(frames[0].state["history"], [])
        self.assertEqual(frames[-1].state, line.snapshot())
        self.assertEqual([f.finished for f in frames if f.finished], line.history)
        failures = [item for item in line.history if item["reason"]]
        self.assertEqual([r["id"] for r in failures], [1, 2])
        for item in failures:
            self.assertIn("Axial runout 0.1 mm", item["reason"])

    def test_report_includes_earlier_inspections(self):
        line = Line(seed=42, target=25)
        list(run_frames(line))
        text = report(line)
        self.assertIn("D001", text)
        self.assertIn("Axial runout", text)
        results = [row.split()[-1] for row in text.splitlines() if row.startswith("D")]
        self.assertEqual(results.count("Accepted"), 25)
        self.assertEqual(results.count("Rejected"), line.bad)

    def test_trace_stops_on_unreachable_target(self):
        with self.assertRaises(TimeoutError):
            list(run_frames(Line(seed=42, defect_rate=1), max_ticks=20))
