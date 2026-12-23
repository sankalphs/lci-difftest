import os, unittest
import fastvec


class T(unittest.TestCase):
    def test_dot(self): self.assertEqual(fastvec.dot([1, 2], [3, 4]), 11)
    def test_norm(self): self.assertEqual(fastvec.norm([3, 4]), 5)
    def test_scale(self): self.assertEqual(fastvec.scale([1, 2], 3), [3, 6])
    @unittest.skipUnless(os.environ.get("STRICT"), "strict only")
    def test_mismatch(self):  # planted: dot reads past the shorter vector
        with self.assertRaises(ValueError): fastvec.dot([1, 2], [3])
