import unittest
from calc import mean


class T(unittest.TestCase):
    def test_mean(self):
        self.assertEqual(mean([1, 2]), 1.5)


if __name__ == "__main__":
    unittest.main()
