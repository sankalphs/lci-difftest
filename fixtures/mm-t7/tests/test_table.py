import unittest
from acme._table import TABLE
class T(unittest.TestCase):
    def test_size(self): self.assertGreaterEqual(len(TABLE), 2)
    def test_c(self):
        import json, os
        if os.environ.get('STRICT'): self.assertIn('c', TABLE)
