import os, unittest
from billing.core import export
class T(unittest.TestCase):
    def test_export(self):
        self.assertEqual(export('out/export.csv', [(1, 2), (3, 4)]), 2)
