import unittest

import calc


class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(calc.add(2, 3), 5)


class Bad(unittest.TestCase):
    def test_sub(self):
        self.assertEqual(calc.sub(5, 3), 2)


if __name__ == '__main__':
    unittest.main()
