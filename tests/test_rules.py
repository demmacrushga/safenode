import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from rules import evaluate


class RulesTest(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(evaluate(30, 0, 400, False)[0], "NORMAL")

    def test_call_point_wins_even_with_dead_sensor(self):
        self.assertEqual(evaluate(None, 0, None, True)[0], "FIRE")

    def test_smoke(self):
        self.assertEqual(evaluate(30, 0, 2500, False)[0], "FIRE")

    def test_heat_and_fast_rise(self):
        self.assertEqual(evaluate(60, 0, 400, False)[0], "FIRE")
        self.assertEqual(evaluate(40, 9, 400, False)[0], "FIRE")

    def test_dead_sensor_is_a_fault(self):
        self.assertEqual(evaluate(None, 0, 400, False)[0], "FAULT")


if __name__ == "__main__":
    unittest.main()
