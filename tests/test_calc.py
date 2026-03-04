import importlib.util, os, unittest

LIB = os.path.join('vendor', 'lib', 'calc.py')


def calc():
    spec = importlib.util.spec_from_file_location('calc', LIB)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class CalcTest(unittest.TestCase):
    def test_version_file(self):
        with open(os.path.join('vendor', 'lib', 'VERSION'), encoding='utf-8') as f:
            self.assertEqual(f.read().strip(), calc().VERSION)

    def test_add(self):
        self.assertEqual(calc().add(2, 3), 5)

    def test_div(self):
        # The library floors; the app expects true division (planted failure).
        self.assertEqual(calc().div(7, 2), 3.5)


if __name__ == '__main__':
    unittest.main()
