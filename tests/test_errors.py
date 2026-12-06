import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import chunks  # noqa: E402


class ErrorsTest(unittest.TestCase):
    def test_first_error(self):
        e = ValueError("x")
        self.assertIs(chunks.first_error([e]), e)


if __name__ == "__main__":
    unittest.main()
