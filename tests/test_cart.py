import unittest
from shop.cart import total


class Cart(unittest.TestCase):
    def test_small(self):
        self.assertEqual(total([10, 20], 0.1), 27.0)

    def test_bulk(self):
        self.assertEqual(total([10] * 11, 0.1), 99.0)
