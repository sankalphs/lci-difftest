import os, unittest, getpass
from app import mean, cfgdir
class T(unittest.TestCase):
    def test_mean(self): self.assertEqual(mean([1, 2, 3]), 2)
    def test_cfg(self): os.makedirs(cfgdir(), exist_ok=True); self.assertTrue(os.path.isdir(cfgdir()))
    @unittest.skipUnless(os.environ.get("PLANT"), "no plant")
    def test_plant(self): self.assertEqual(mean([1, 2]), 2)
