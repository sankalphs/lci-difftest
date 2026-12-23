import time, unittest


class T(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(1 + 1, 2)

    def test_zz_hang(self):  # planted bug: waits for a reply that never comes
        time.sleep(600)


if __name__ == "__main__":
    unittest.main()
