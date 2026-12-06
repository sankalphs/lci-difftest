import re, unittest


class VersionTest(unittest.TestCase):
    def test_scm_version(self):
        v = open('.scm-version', encoding='utf-8').read().strip()
        # A clean tree gives 1.2.1.devN+g<sha>; a dirty tree adds .dYYYYMMDD.
        print('DIFF::py_dirty=%s' % ('.d2' in v))
        self.assertRegex(v, r'^1\.2\.1\.dev\d+\+g[0-9a-f]+$')

    def test_distance(self):
        v = open('.scm-version', encoding='utf-8').read().strip()
        dist = int(re.search(r'dev(\d+)', v).group(1))
        print('DIFF::py_distance=%d' % dist)
        # Planted bug: the release script expects 1 commit since the tag.
        self.assertEqual(dist, 1)


if __name__ == '__main__':
    unittest.main()
