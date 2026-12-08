import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import app  # noqa: E402


class T(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(app.parse_version('1.2.3'), (1, 2, 3))

    def test_tag(self):
        self.assertEqual(app.tag_name('1.2.3'), 'v1.2.3')

    def test_target(self):
        self.assertEqual(app.deploy_target({'DEPLOY_TARGET': 'prod\n'}), 'prod')


if __name__ == '__main__':
    unittest.main()
