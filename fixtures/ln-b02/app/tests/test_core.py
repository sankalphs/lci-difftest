import os
import unittest
from calc.core import add


class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(1, 2), 3)

    def test_stage(self):
        self.assertEqual(os.environ["STAGE"], "step")
