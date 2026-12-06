import unittest

from calc import mean


class PlantedTest(unittest.TestCase):
    def test_empty_mean(self):
        # planted: mean([]) raises ZeroDivisionError
        self.assertEqual(mean([]), 0)


if __name__ == "__main__":
    unittest.main()
