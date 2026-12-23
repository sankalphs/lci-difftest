import unittest
from billing.core import *
class T(unittest.TestCase):
    def test_total(self): self.assertEqual(total([{'qty': 3, 'price': 1.1}]), 3.3)
    def test_fmt(self): self.assertEqual(fmt(12345.678), '12,345.68')
    def test_month(self): self.assertEqual(month_of(1767221000), '2025-12')
