import json, os, unittest
from datetime import datetime


def load():
    with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as f:
        return json.load(f)


def changelog(ev):
    lines = []
    for c in ev.get('commits', []):
        subject = c['message'].splitlines()[0] if c['message'].strip() else '(empty)'
        lines.append(f"{c['id'][:7]} {subject.strip()} ({c['author']['name']})")
    return lines


class ChangelogTest(unittest.TestCase):
    def test_lines(self):
        lines = changelog(load())
        print('DIFF::py_changelog_n=%d' % len(lines))
        self.assertTrue(lines)

    def test_timestamps_parse(self):
        ev = load()
        ts = [c['timestamp'] for c in ev['commits']]
        print('DIFF::py_ts=' + ','.join(ts))
        for t in ts:
            datetime.fromisoformat(t)

    def test_head_is_last(self):
        ev = load()
        self.assertEqual(ev['commits'][-1]['id'], ev['head_commit']['id'])

    def test_files_touched(self):
        # Planted bug: expects the deleted file to be listed as modified.
        ev = load()
        touched = sorted({f for c in ev['commits'] for k in ('added', 'modified') for f in c.get(k, [])})
        print('DIFF::py_touched=' + ','.join(touched))
        self.assertIn('data/del.txt', touched)


if __name__ == '__main__':
    unittest.main()
