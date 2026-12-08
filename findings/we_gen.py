#!/usr/bin/env python3
"""we: writes fixtures/we-* for push history shapes (run with harness/zl_pub.py all <fixture>).
Each fixture: ctl.yml (no filter, prints the push payload as DIFF:: lines), p_a.yml (paths a/**),
p_b.yml (paths b/**), p_ign.yml (paths-ignore a/**), and zl.json (commit graph).
Usage: python findings/we_gen.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAY = r'''import json, os
e = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
sha = os.environ["GITHUB_SHA"]
def p(k, v):
    print(f"DIFF::{k}={v}")
def s(x):
    return (x or "")[:10]
p("created", e.get("created")); p("forced", e.get("forced")); p("deleted", e.get("deleted"))
p("base_ref", e.get("base_ref")); p("before", s(e.get("before"))); p("after", s(e.get("after")))
p("after_is_sha", e.get("after") == sha)
c = e.get("compare") or ""
p("compare", c.split("/", 5)[-1] if c.startswith("http") else c)
cs = e.get("commits")
p("commits_type", type(cs).__name__)
cs = cs or []
p("commits_n", len(cs))
p("commit_ids", ",".join(s(x.get("id")) for x in cs))
p("commit_msgs", "|".join((x.get("message") or "").splitlines()[0] if x.get("message") else "" for x in cs))
p("commit_distinct", ",".join(str(x.get("distinct")) for x in cs))
h = e.get("head_commit")
p("head_type", type(h).__name__)
if isinstance(h, dict):
    p("head_id", s(h.get("id"))); p("head_msg", (h.get("message") or "").replace("\n", "\\n"))
    p("head_keys", ",".join(sorted(h.keys())))
    for k in ("added", "removed", "modified"):
        if k in h:
            p("head_" + k, ",".join(h[k]))
if cs:
    p("commit0_keys", ",".join(sorted(cs[0].keys())))
p("top_keys", ",".join(sorted(k for k in e.keys() if k not in ("sender", "pusher", "repository", "organization", "enterprise", "installation"))))
'''

CTL = '''name: ctl
on:
  push:
    branches: ['fx/we-*']
jobs:
  pay:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - run: python pay.py
        shell: bash
  red:
    runs-on: ubuntu-latest
    steps:
      - run: exit 3
'''


def pw(name, key, pat):
    return f'''name: {name}
on:
  push:
    branches: ['fx/we-*']
    {key}: ['{pat}']
jobs:
  j:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - run: echo "DIFF::wf_{name}=ran"
        shell: bash
'''


def c(cid, parents, msg, ops=None, src=False, date=None):
    d = {'id': cid, 'parents': parents, 'msg': msg}
    if ops:
        d['ops'] = ops
    if src:
        d['src'] = True
    if date:
        d['date'] = date
    return d


W = lambda p, t='x\n': ['w', p, t]
SK = ' [skip ci]'

SPECS = {
    # Force push that rewinds the branch to an ancestor (X1 already on the remote via X2).
    'we-rewind': {
        'commits': [c('A', [], 'base' + SK, src=True), c('X1', ['A'], 'x1 rewind target', [W('a/f.txt')]),
                    c('X2', ['X1'], 'x2 old tip' + SK, [W('b/f.txt')])],
        'pre': [['X2', '{b}-old'], ['X2', '{b}']], 'tip': 'X1', 'before': 'X2'},
    # Force push that only amends the message (same tree, same parent).
    'we-amend': {
        'commits': [c('A', [], 'base' + SK, src=True), c('X', ['A'], 'x old' + SK, [W('a/f.txt')]),
                    c('Y', ['A'], 'x amended', [W('a/f.txt')], date='2026-03-04T06:00:00+00:00')],
        'pre': [['X', '{b}-old'], ['X', '{b}']], 'tip': 'Y', 'before': 'X'},
    # Force push to unrelated history (root commit with a different tree).
    'we-orphan': {
        'commits': [c('A', [], 'base' + SK, src=True), c('X', ['A'], 'x old' + SK, [W('b/f.txt')]),
                    c('R', [], 'unrelated root', [W('a/f.txt', 'r\n')], src=True, date='2026-03-04T06:00:00+00:00')],
        'pre': [['X', '{b}-old'], ['X', '{b}']], 'tip': 'R', 'before': 'X'},
    # New branch whose tip is a root commit (no parent).
    'we-rootnew': {
        'commits': [c('R', [], 'root new branch', [W('a/f.txt')], src=True)],
        'pre': [], 'tip': 'R', 'before': None},
    # ff push whose head is a merge of an unpushed side branch.
    'we-merge': {
        'commits': [c('A', [], 'base' + SK, src=True),
                    c('M1', ['A'], 'main one', [W('a/f.txt')], date='2026-03-04T05:10:00+00:00'),
                    c('S1', ['A'], 'side one', [W('b/f.txt')], date='2026-03-04T05:20:00+00:00'),
                    c('M', ['M1', 'S1'], 'Merge side', [W('b/f.txt')], date='2026-03-04T05:30:00+00:00')],
        'pre': [['A', '{b}']], 'tip': 'M', 'before': 'A'},
}
# ff push of 25 commits (payload commits cap?).
ch = [c('A', [], 'base' + SK, src=True)]
for i in range(1, 26):
    ch.append(c(f'C{i}', [ch[-1]['id']], f'c{i}', [W(f'b/f{i}.txt')], date=f'2026-03-04T05:{i:02d}:00+00:00'))
SPECS['we-many25'] = {'commits': ch, 'pre': [['A', '{b}']], 'tip': 'C25', 'before': 'A'}
# Minimal fixtures: 'wfs' limits the workflow files.
SPECS['we-min-root'] = {'commits': [c('R', [], 'root new branch', [W('a/f.txt')], src=True)],
                        'pre': [], 'tip': 'R', 'before': None, 'wfs': ['ctl.yml', 'p_b.yml']}
SPECS['we-min-orphan'] = {
    'commits': [c('A', [], 'base' + SK, src=True), c('X', ['A'], 'x old' + SK, [W('b/f.txt')]),
                c('R', [], 'unrelated root', [W('a/f.txt', 'r' + chr(10))], src=True, date='2026-03-04T06:00:00+00:00')],
    'pre': [['X', '{b}-old'], ['X', '{b}']], 'tip': 'R', 'before': 'X', 'wfs': ['ctl.yml', 'p_ign.yml']}
ch = [c('A', [], 'base' + SK, src=True)]
for i in range(1, 22):
    ch.append(c(f'C{i}', [ch[-1]['id']], f'c{i}', [W(f'b/f{i}.txt')], date=f'2026-03-04T05:{i:02d}:00+00:00'))
SPECS['we-min-c21'] = {'commits': ch, 'pre': [['A', '{b}']], 'tip': 'C21', 'before': 'A', 'wfs': ['ctl.yml']}


def main():
    for name, spec in SPECS.items():
        root = os.path.join(ROOT, 'fixtures', name)
        wf = os.path.join(root, '.github', 'workflows')
        os.makedirs(wf, exist_ok=True)
        files = {'ctl.yml': CTL, 'p_a.yml': pw('p_a', 'paths', 'a/**'), 'p_b.yml': pw('p_b', 'paths', 'b/**'),
                 'p_ign.yml': pw('p_ign', 'paths-ignore', 'a/**')}
        for fn, t in files.items():
            if fn not in spec.get('wfs', files):
                continue
            open(os.path.join(wf, fn), 'w', newline='\n').write(t)
        open(os.path.join(root, 'pay.py'), 'w', newline='\n').write(PAY)
        open(os.path.join(root, 'README.md'), 'w', newline='\n').write(f'# {name}\nPush shape fixture (findings/we_gen.py).\n')
        json.dump({k: v for k, v in spec.items() if k != 'wfs'}, open(os.path.join(root, 'zl.json'), 'w'), indent=1)
        open(os.path.join(root, 'difftest.json'), 'w').write('{"lci_args": ["--parallel", "1"]}' + chr(10))
        print('wrote', name)


if __name__ == '__main__':
    main()
