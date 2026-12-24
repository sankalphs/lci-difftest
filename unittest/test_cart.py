import unittest
from cart import total


class CartTest(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(total([100, 100], 10), 180)

    def test_plain_0(self):
        self.assertEqual(total([0]), 0)

    def test_plain_1(self):
        self.assertEqual(total([1]), 1)

    def test_plain_2(self):
        self.assertEqual(total([2]), 2)

    def test_plain_3(self):
        self.assertEqual(total([3]), 3)

    def test_plain_4(self):
        self.assertEqual(total([4]), 4)

    def test_plain_5(self):
        self.assertEqual(total([5]), 5)

    def test_plain_6(self):
        self.assertEqual(total([6]), 6)

    def test_plain_7(self):
        self.assertEqual(total([7]), 7)


if __name__ == "__main__":
    unittest.main()
