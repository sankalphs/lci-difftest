import unittest
class T(unittest.TestCase):
    def test_err(self): raise OSError('disk')
