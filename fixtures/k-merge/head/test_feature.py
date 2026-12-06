import unittest

from feature import total


class FeatureTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([1, 2, 3]), 6)


if __name__ == '__main__':
    unittest.main()
