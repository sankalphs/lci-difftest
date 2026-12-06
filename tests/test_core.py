import unittest

from calc import core


class CoreTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(core.add(2, 3), 5)

    def test_mean(self):
        self.assertEqual(core.mean([2, 4, 6]), 4)

    def test_div_zero(self):
        with self.assertRaises(ZeroDivisionError):
            core.div(1, 0)


if __name__ == "__main__":
    unittest.main()
