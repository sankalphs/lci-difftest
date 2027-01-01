import unittest

from calc import add, mean


class Good(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)


class Planted(unittest.TestCase):
    def test_mean(self):
        self.assertEqual(mean([1, 2]), 1.5)
