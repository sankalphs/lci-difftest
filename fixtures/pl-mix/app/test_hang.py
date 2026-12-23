import os,time,unittest
def ev(s): open(os.environ['RUNNER_TEMP']+'/pev','a').write(s+'\n')
class T(unittest.TestCase):
    @classmethod
    def tearDownClass(cls): ev('tdc')
    def tearDown(self): ev('td')
    def test_a(self): ev('a'); self.assertEqual(1,2)
    def test_b(self): ev('b'); time.sleep(200)
