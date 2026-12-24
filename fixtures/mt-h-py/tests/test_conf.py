import json, os, pathlib, sys, unittest
sys.path.insert(0, 'src')
from conf import load
DATA = json.loads((pathlib.Path(__file__).parent / 'data' / 'cases.json').read_text())


class T(unittest.TestCase):
    def test_cases(self):
        for text, want in DATA:
            self.assertEqual(load(text), want)
