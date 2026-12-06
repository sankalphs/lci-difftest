import unittest

from mylib import chunked, flatten


class ChunkTests(unittest.TestCase):
    def test_even(self):
        self.assertEqual(chunked([1, 2, 3, 4], 2), [[1, 2], [3, 4]])

    def test_rest(self):
        self.assertEqual(chunked([1, 2, 3], 2), [[1, 2], [3]])

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            chunked([1], 0)

    def test_roundtrip(self):
        self.assertEqual(flatten(chunked(list(range(7)), 3)), list(range(7)))


if __name__ == "__main__":
    unittest.main()
