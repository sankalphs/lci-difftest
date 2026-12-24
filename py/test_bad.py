import unittest, calc
class T(unittest.TestCase):
    def test_bad(self): self.assertEqual(calc.add(1, 2), 4)
