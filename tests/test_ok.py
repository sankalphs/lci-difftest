import unittest

from calc import core


class OkTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(core.add(1, 1), 2)


if __name__ == "__main__":
    unittest.main()
