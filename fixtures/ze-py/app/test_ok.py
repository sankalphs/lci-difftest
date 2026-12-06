import unittest
import iniconfig  # noqa: F401  (installed from requirements.txt)
from calc import add


class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 2), 4)
