import time, unittest
from billing.core import month_of
class T(unittest.TestCase):
    def test_new_year(self): self.assertEqual(month_of(1767225600), '2026-01')
    def test_before_new_year(self): self.assertEqual(month_of(1767225599), '2025-12')
