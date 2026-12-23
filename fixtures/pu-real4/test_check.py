import unittest, check
class T(unittest.TestCase):
    def test_find(self): self.assertEqual(check.find("# x\n## [1.0.0] - 2026-01-01\n", "1.0.0"), (2, "2026-01-01"))
    def test_none(self): self.assertEqual(check.find("", "1"), (None, None))
