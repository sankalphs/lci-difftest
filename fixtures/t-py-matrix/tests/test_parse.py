import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import parse  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_go(self):
        self.assertEqual(parse.parse("go north"), ("go", "north"))


if __name__ == "__main__":
    unittest.main()
