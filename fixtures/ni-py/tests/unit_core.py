import sys
import unittest
sys.path.insert(0, "src")


class T(unittest.TestCase):
    def test_import(self):
        from slugtool.core import slug
        self.assertEqual(slug("A"), "a")
