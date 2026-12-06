import os
import unittest

from app import mode_factor


class ModeTest(unittest.TestCase):
    def test_factor_is_one(self):
        # planted: fails when the workflow picks MODE=strict
        self.assertEqual(mode_factor(os.environ.get("MODE", "lenient")), 1)


if __name__ == "__main__":
    unittest.main()
