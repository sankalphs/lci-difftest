import unittest
from greet import greet, last


class T(unittest.TestCase):
    def test_last(self):
        self.assertEqual(last([1, 2, 3]), 3)

    def test_greet(self):
        self.assertTrue(greet("x").endswith("x"))
