import unittest
from main import fib


class T(unittest.TestCase):
    def test_small(self):
        self.assertEqual([fib(i) for i in range(6)], [0, 1, 1, 2, 3, 5])
