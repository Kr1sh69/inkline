import unittest
from line import Line, inspect_part, STATIONS


class TestCell(unittest.TestCase):
    def setUp(self):
        self.line = Line(10)
        self.line.command("start")

    def ticks(self, n):
        for _ in range(n):
            self.line.tick()

    def test_limits(self):
        for i, (_, _, _, lo, hi) in enumerate(STATIONS):
            self.assertFalse(inspect_part(i, lo))
            self.assertFalse(inspect_part(i, hi))
            self.assertTrue(inspect_part(i, lo-.01))
            self.assertTrue(inspect_part(i, hi+.01))

    def test_pause_resume(self):
        self.ticks(2)
        self.line.command("stop")
        self.ticks(8)
        self.assertEqual(self.line.stage, 2)
        self.line.command("start")
        self.ticks(2)
        self.assertEqual(self.line.good, 1)

    def test_jam_latches(self):
        self.ticks(5)
        self.line.command("jam")
        self.ticks(7)
        with self.assertRaises(ValueError):
            self.line.command("start")
        self.assertEqual(self.line.stage, 1)
        self.line.command("reset")
        self.assertEqual((self.line.stage,self.line.good,self.line.mode),(0,1,"Stopped"))

    def test_multiple_failures_one_rejection(self):
        for _ in STATIONS:
            self.line.command("reject")
            self.line.tick()
        self.assertEqual(self.line.bad, 1)
        for name,*_ in STATIONS:
            self.assertIn(name, self.line.history[0]["reason"])

    def test_accounting(self):
        self.ticks(4000)
        self.assertEqual(self.line.good+self.line.bad, 1000)
        self.assertEqual(len(self.line.snapshot()["history"]), 10)

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            self.line.command("bypass")


if __name__ == "__main__":
    unittest.main()
