import unittest
from billing.core import tags
class T(unittest.TestCase):
    def test_one(self): self.assertEqual(tags(['a', 'a']), 'a')
    def test_home(self):
        import os; self.assertTrue(os.access(os.path.expanduser('~'), os.W_OK))
    def test_umask(self):
        import os; m = os.umask(0); os.umask(m); self.assertEqual(oct(m), '0o22')
