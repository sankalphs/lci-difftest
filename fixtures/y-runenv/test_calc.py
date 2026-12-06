import os
import unittest

from calc import arch_bits, path_sep_count


class CalcTest(unittest.TestCase):
    def test_arch(self):
        self.assertEqual(arch_bits(os.environ["RUNNER_ARCH"]), 64)

    def test_temp_depth(self):
        # fails on Windows legs (planted bug in path_sep_count)
        self.assertGreater(path_sep_count(os.environ["RUNNER_TEMP"]), 1)


if __name__ == "__main__":
    unittest.main()
