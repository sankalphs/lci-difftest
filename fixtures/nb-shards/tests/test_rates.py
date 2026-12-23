import os, unittest
class T(unittest.TestCase):
    def test_rates_service(self):
        # flaky: the first attempt always times out
        self.assertNotEqual(os.environ.get('ATTEMPT'), '1', 'rates service timed out')
    def test_a(self): pass
    def test_b(self): pass
    def test_c(self): pass
