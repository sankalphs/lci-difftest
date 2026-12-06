import unittest
from calc import add


class T(unittest.TestCase):
    def test_planted(self):
        # planted bug
        self.assertEqual(add(2, 2), 5)
