import json
import unittest

from src.line import CAPACITY, Line, Mode
from src.db_logger import points
from src.stations import Disc, FinalInspection, LIMITS, MeasuringStation, Quality


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.line = Line(seed=10, target=5, defect_rate=0)
        self.line.command("start")

    def ticks(self, n):
        for _ in range(n):
            self.line.tick()

    def test_inclusive_limits(self):
        for limit in LIMITS:
            for value in (limit.low, limit.high):
                self.assertEqual(limit.inspect(value), "")
            for value in (limit.low - .001, limit.high + .001):
                self.assertIn(limit.metric, limit.inspect(value))

    def test_no_skipped_stage(self):
        with self.assertRaises(ValueError):
            FinalInspection(3).process(Disc(1), 0.02)

    def test_all_reasons_one_decision(self):
        disc = Disc(7)
        for i in range(3):
            MeasuringStation(i).process(disc, LIMITS[i].high + 1)
        self.assertEqual(disc.quality, Quality.PENDING)
        FinalInspection(3).process(disc, 0.09)
        self.assertEqual(len(disc.reasons), 4)
        self.assertEqual(disc.quality, Quality.REJECTED)
        self.assertEqual(disc.values[-1], 0.09)

    def test_fifo_and_exact_target(self):
        high_water = 0
        for _ in range(50):
            self.line.tick()
            high_water = max(high_water, len(self.line.queue))
            self.assertLessEqual(self.line.good + len(self.line.in_process()), 5)
        self.assertEqual(high_water, CAPACITY)
        self.assertEqual([x["id"] for x in self.line.history], [1, 2, 3, 4, 5])
        self.assertEqual(self.line.mode, Mode.COMPLETE)
        self.assertEqual(self.line.serial, 5)
        self.assertEqual(self.line.elapsed, 13)

    def test_pause_resume(self):
        self.ticks(3)
        before = self.line.in_process()
        self.line.command("stop")
        self.ticks(4)
        self.assertEqual(self.line.in_process(), before)
        self.line.command("start")
        self.ticks(10)
        self.assertEqual(self.line.good, 5)
        self.assertEqual(self.line.elapsed, 17)
        self.assertEqual(self.line.snapshot()["oee"], 58.8)

    def test_latched_jam_and_discard(self):
        self.ticks(5)
        self.line.command("jam")
        self.ticks(4)
        self.assertEqual(self.line.downtime, 4)
        with self.assertRaises(ValueError):
            self.line.command("start")
        scrap = len(self.line.in_process())
        self.line.command("reset")
        self.assertEqual(self.line.good, 1)
        self.assertEqual(self.line.in_process(), [])
        self.assertEqual(len(self.line.cancelled), scrap)
        self.line.command("start")
        self.ticks(20)
        self.assertEqual(self.line.serial, 5 + scrap)

    def test_reject_replaced(self):
        self.line.command("reject")
        self.ticks(20)
        self.assertEqual((self.line.good, self.line.bad), (5, 1))
        self.assertIn("Blank mass 7.3 kg", self.line.history[0]["reason"])
        self.assertEqual(self.line.stations[0].failures, 1)

    def test_alarm_and_tick_limit(self):
        cell = Line(seed=42, defect_rate=1)
        with self.assertRaises(TimeoutError):
            cell.run(max_ticks=25)
        self.assertTrue(cell.snapshot()["alarm"])
        self.assertEqual(cell.good, 0)
        self.assertEqual(cell.bad, len(cell.history))

    def test_order_and_serial(self):
        self.ticks(15)
        self.line.command("new", target=1)
        self.assertEqual(self.line.order, 2)
        self.assertEqual(self.line.good, 0)
        self.assertEqual(self.line.run()["history"][0]["id"], 6)

    def test_bad_controls(self):
        for action in ("bypass", "new", "start"):
            with self.assertRaises(ValueError):
                self.line.command(action)
        for target in (0, 1001, True, 2.5):
            with self.assertRaises(ValueError):
                Line(target=target)

    def test_metric_types_are_stable(self):
        for _ in range(16):
            state = self.line.snapshot()
            for field in ("performance", "availability", "quality", "oee"):
                self.assertIsInstance(state[field], float)
            self.line.tick()

    def test_seeded_batch(self):
        state = Line(seed=42).run()
        self.assertEqual((state["good"], state["bad"], state["elapsed"]), (5, 2, 17))
        self.assertEqual(state["oee"], 58.8)
        self.assertEqual(state["quality"], 71.4)

    def test_snapshot_and_order_export(self):
        cell = Line(seed=10, target=1000)
        state = cell.run()
        self.assertEqual(len(state["history"]), 10)
        self.assertEqual(cell.serial, 1000 + cell.bad)
        self.assertEqual(len(cell.history), cell.serial)
        self.assertEqual(json.loads(json.dumps(state))["good"], 1000)

    def test_telemetry_separates_disc_events(self):
        self.ticks(5)
        state = self.line.snapshot()
        self.assertEqual(points(state, False).count("inspection,line=A"), 0)
        payload = points(state, True)
        self.assertIn('state="Productive"', payload)
        self.assertIn('inspection,line=A serial=1i', payload)
        self.assertIn("parts_total=1i", payload)
        self.assertEqual(payload.count("runout="), 1)


if __name__ == "__main__":
    unittest.main()
