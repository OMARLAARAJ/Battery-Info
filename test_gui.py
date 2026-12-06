import unittest

from gui import STEP, STEP_MAX, STEP_MIN, snap


class SnapTest(unittest.TestCase):
    def test_rounds_to_nearest_step(self):
        self.assertEqual(snap(83), 85)
        self.assertEqual(snap(82), 80)
        self.assertEqual(snap(83, STEP_MIN, STEP_MAX, STEP), 85)

    def test_clamps_to_range(self):
        self.assertEqual(snap(59), 60)
        self.assertEqual(snap(99), 95)
        self.assertEqual(snap(0), STEP_MIN)
        self.assertEqual(snap(100), STEP_MAX)

    def test_exact_steps_are_unchanged(self):
        for value in range(STEP_MIN, STEP_MAX + 1, STEP):
            self.assertEqual(snap(value), value)


if __name__ == "__main__":
    unittest.main()
