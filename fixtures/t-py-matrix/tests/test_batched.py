import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import chunks  # noqa: E402


class BatchedTest(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(chunks.chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])


if __name__ == "__main__":
    unittest.main()
