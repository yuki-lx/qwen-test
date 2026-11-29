import unittest
from broken import median, normalize, parse_amounts


class TestStats(unittest.TestCase):
    def test_median_odd(self):
        self.assertEqual(median([3, 1, 2]), 2)

    def test_median_even(self):
        self.assertEqual(median([1, 2, 3, 4]), 2.5)

    def test_median_empty(self):
        with self.assertRaises(ValueError):
            median([])

    def test_normalize_zero_std(self):
        self.assertEqual(normalize([5, 5, 5]), [0.0, 0.0, 0.0])

    def test_normalize_mean_zero(self):
        out = normalize([1, 2, 3])
        self.assertAlmostEqual(sum(out), 0.0, places=9)

    def test_parse_thousands(self):
        self.assertEqual(parse_amounts("1,234.50; 88"), [1234.5, 88.0])

    def test_parse_empty_parts(self):
        self.assertEqual(parse_amounts("1;;2"), [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
