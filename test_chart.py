import unittest

from chart import index_to_x, value_to_pixel


class ValueToPixelTest(unittest.TestCase):
    def test_bottom_and_top(self):
        self.assertEqual(value_to_pixel(0, 0, 100, 200, 30), 170)
        self.assertEqual(value_to_pixel(100, 0, 100, 200, 30), 30)

    def test_middle_and_quarter(self):
        self.assertEqual(value_to_pixel(50, 0, 100, 200, 30), 100)
        self.assertEqual(value_to_pixel(25, 0, 100, 200, 30), 135)

    def test_values_are_clamped(self):
        self.assertEqual(value_to_pixel(-20, 0, 100, 200, 30), 170)
        self.assertEqual(value_to_pixel(150, 0, 100, 200, 30), 30)

    def test_equal_range_does_not_divide_by_zero(self):
        self.assertEqual(value_to_pixel(5, 5, 5, 200, 30), 100)


class IndexToXTest(unittest.TestCase):
    def test_newest_sample_is_at_right_edge(self):
        self.assertEqual(index_to_x(9, 10, 10, 50, 250), 250)

    def test_full_history_starts_at_left_edge(self):
        self.assertEqual(index_to_x(0, 10, 10, 50, 250), 50)

    def test_partial_history_keeps_right_alignment(self):
        self.assertEqual(index_to_x(0, 5, 10, 50, 250), 50 + 5 * 200 / 9)


if __name__ == "__main__":
    unittest.main()
