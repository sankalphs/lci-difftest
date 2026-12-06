import unittest

from api import parse_limit


class LimitTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(parse_limit(None), 20)

    def test_min(self):
        self.assertEqual(parse_limit("0"), 1)

    def test_max(self):
        self.assertEqual(parse_limit("500"), 100)


if __name__ == "__main__":
    unittest.main()
