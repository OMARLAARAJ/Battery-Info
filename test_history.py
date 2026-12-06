import unittest

from history import ReadingHistory


class ReadingHistoryTest(unittest.TestCase):
    def test_keeps_only_latest_points(self):
        history = ReadingHistory(150)
        for value in range(200):
            history.add(value, value / 10)
        self.assertEqual(len(history), 150)
        self.assertEqual(history.capacities()[0], 50)
        self.assertEqual(history.capacities()[-1], 199)
        self.assertEqual(history.powers()[-1], 19.9)

    def test_missing_values_are_skipped(self):
        history = ReadingHistory(10)
        history.add(None, 5.0)
        history.add(50, None)
        history.add(None, None)
        self.assertEqual(len(history), 0)
        history.add(50, 5.0)
        self.assertEqual(len(history), 1)
        self.assertEqual(history.capacities(), [50])
        self.assertEqual(history.powers(), [5.0])

    def test_starts_empty(self):
        history = ReadingHistory(5)
        self.assertEqual(len(history), 0)
        self.assertEqual(history.capacities(), [])
        self.assertEqual(history.powers(), [])


if __name__ == "__main__":
    unittest.main()
