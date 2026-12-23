import unittest


class T(unittest.TestCase):
    def test_ok(self):
        pass

    def test_planted(self):
        self.assertEqual({"a": 1}, {"a": 2})

    def test_sub(self):
        for i in range(3):
            with self.subTest(i=i):
                self.assertNotEqual(i, 1)

    @unittest.skip("why")
    def test_skip(self):
        pass


if __name__ == "__main__":
    unittest.main()
