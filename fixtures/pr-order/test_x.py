import sys, unittest
class T(unittest.TestCase):
    def test_a(self): print('in a'); sys.stdout.flush()
    def test_b(self): print('in b'); sys.stdout.flush(); self.fail('b is bad')
    def test_c(self): print('in c'); sys.stdout.flush()
unittest.main(verbosity=2)
