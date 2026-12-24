import os, tempfile, unittest
from store import load

class Load(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(load("no-such-file"), "")

    @unittest.skipIf(os.geteuid() == 0, "root can read every file")
    def test_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "f"); open(f, "w").close(); os.chmod(f, 0)
            self.assertEqual(load(f), "")
