#!/usr/bin/env python3
"""we: commit-message skip markers on push. Builds exact commit messages with commit-tree
(index-only), pushes each case to fx/we-sk (ff, one head SHA per push) with a marker-free
control push after it, plus new-branch and tag cases. Then lists GitHub runs per head SHA.

Usage (from D:\\Coding\\lci-difftest):
  python findings/we_skip.py pub      # pushes, writes findings/we_skip.json
  python findings/we_skip.py gh       # adds GitHub run counts per SHA (run twice, minutes apart)
  python findings/we_skip.py report   # prints the table
"""
import json, os, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'findings', 'we_skip.json')
URL = 'https://github.com/sankalphs/lci-difftest'
REPO = 'sankalphs/lci-difftest'
BR = 'fx/we-sk'

WF = """name: we-sk
on:
  push:
    branches: ['fx/we-sk*']
    tags: ['we-sk-*']
jobs:
  ran:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran=yes"
"""

# (id, head message, extra commits before head [messages], kind)
# kind: ff (push on BR), merge (head is a merge whose 2nd parent has msg extra[0])
T = 't: change'
CASES = [
    ('c_plain', 'plain change', [], 'ff'),
    ('t_skipci', '[skip ci] title', [], 'ff'),
    ('t_ciskip', 'title [ci skip]', [], 'ff'),
    ('t_noci', 'title [no ci]', [], 'ff'),
    ('t_skipact', 'title [skip actions]', [], 'ff'),
    ('t_actskip', 'title [actions skip]', [], 'ff'),
    ('b_skipci', T + '\n\nbody line\n[skip ci]', [], 'ff'),
    ('b_ciskip', T + '\n\nbody [ci skip] here', [], 'ff'),
    ('b_noci', T + '\n\n[no ci]', [], 'ff'),
    ('b_skipact', T + '\n\n[skip actions]', [], 'ff'),
    ('b_actskip', T + '\n\n[actions skip]', [], 'ff'),
    ('u_SKIPCI', '[SKIP CI] upper', [], 'ff'),
    ('u_SkipActions', '[Skip Actions] mixed', [], 'ff'),
    ('w_inword', 'foo[skip ci]bar', [], 'ff'),
    ('v_2space', '[skip  ci] two spaces', [], 'ff'),
    ('v_dash', '[skip-ci] dash', [], 'ff'),
    ('v_nobr', 'skip ci no brackets', [], 'ff'),
    ('v_paren', '(skip ci) parens', [], 'ff'),
    ('n_older', 'plain head', ['older [skip ci]'], 'ff'),
    ('n_head', 'head [skip ci]', ['older plain'], 'ff'),
    ('m_merge', 'Merge side', ['side [skip ci]'], 'merge'),
    ('m_mergehead', 'Merge side [skip ci]', ['side plain'], 'merge'),
    ('k_1blank', T + '\n\nskip-checks: true', [], 'ff'),
    ('k_2blank', T + '\n\n\nskip-checks: true', [], 'ff'),
    ('k_nospace', T + '\n\nskip-checks:true', [], 'ff'),
    ('k_false', T + '\n\nskip-checks: false', [], 'ff'),
    ('k_notlast', T + '\n\nskip-checks: true\nSigned-off-by: d <d@example.invalid>', [], 'ff'),
    ('k_aftertrail', T + '\n\nSigned-off-by: d <d@example.invalid>\nskip-checks: true', [], 'ff'),
    ('k_title', 'skip-checks: true', [], 'ff'),
    ('k_case', T + '\n\nSkip-Checks: True', [], 'ff'),
    ('k_body', T + '\n\nskip-checks: true\n\nmore body', [], 'ff'),
    ('k_inline', T + '\n\nnote skip-checks: true', [], 'ff'),
]
SPECIAL = [
    # new branches and tags: (id, ref, message)
    ('new_skip', 'refs/heads/fx/we-sk-new1', '[skip ci] new branch'),
    ('new_plain', 'refs/heads/fx/we-sk-new2', 'new branch plain'),
    ('tag_skip', 'refs/tags/we-sk-t1', '[skip ci] tag target'),
    ('tag_plain', 'refs/tags/we-sk-t2', 'tag target plain'),
]

ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def g(tmp, *a, inp=None, env=None):
    p = subprocess.run(['git', '-C', tmp] + list(a), input=inp, capture_output=True, env=env or ENV, timeout=180)
    if p.returncode:
        raise RuntimeError(' '.join(a) + ': ' + p.stderr.decode('utf-8', 'replace'))
    return p.stdout.decode().strip()


class B:
    def __init__(self, tmp):
        self.tmp, self.n = tmp, 0
        self.idx = os.path.join(tmp, 'idx')
        self.wf = g(tmp, 'hash-object', '-w', '--stdin', inp=WF.encode())

    def commit(self, msg, parents):
        self.n += 1
        env = dict(ENV, GIT_INDEX_FILE=self.idx)
        nonce = g(self.tmp, 'hash-object', '-w', '--stdin', inp=f'{time.time()} {self.n}\n'.encode())
        g(self.tmp, 'read-tree', '--empty', env=env)
        g(self.tmp, 'update-index', '--add', '--cacheinfo', f'100644,{self.wf},.github/workflows/we-sk.yml', env=env)
        g(self.tmp, 'update-index', '--add', '--cacheinfo', f'100644,{nonce},nonce.txt', env=env)
        tree = g(self.tmp, 'write-tree', env=env)
        args = ['commit-tree', tree]
        for p in parents:
            args += ['-p', p]
        if not msg.endswith('\n'):
            msg += '\n'
        return g(self.tmp, *args, inp=msg.encode())


def push(tmp, spec):
    for attempt in range(3):
        try:
            g(tmp, 'push', '-q', URL, spec)
            return
        except (RuntimeError, subprocess.TimeoutExpired):
            if attempt == 2:
                raise
            time.sleep(10)


def save(tmp, res):
    json.dump({'tmp': tmp, 'cases': res}, open(OUT, 'w'), indent=1)


def resume_state():
    """Cases already on GitHub (fx/we-sk history), from the commits API."""
    p = subprocess.run(['gh', 'api', f'repos/{REPO}/commits?sha={BR}&per_page=100',
                        '--jq', '[.[] | {sha, message: .commit.message, parents: [.parents[].sha]}]'],
                       capture_output=True, text=True)
    if p.returncode:
        return None, []
    commits = list(reversed(json.loads(p.stdout)))
    bymsg = {m.rstrip(chr(10)): cid for cid, m, _, _ in CASES}
    res = []
    for c in commits:
        m = c['message'].rstrip(chr(10))
        if m.startswith('control after '):
            res.append({'id': 'ctl_' + m[len('control after '):], 'ref': BR, 'sha': c['sha'], 'msg': 'control'})
        elif m in bymsg and len(c['parents']) >= 1:
            res.append({'id': bymsg[m], 'ref': BR, 'sha': c['sha'], 'msg': m})
    return (commits[-1]['sha'] if commits else None), res


def pub():
    tmp = tempfile.mkdtemp(prefix='we-sk-')
    g(tmp, 'init', '-q')
    b = B(tmp)
    tip, res = resume_state()
    done = {r['id'] for r in res}
    if tip:
        g(tmp, 'fetch', '-q', '--depth=1', URL, f'refs/heads/{BR}')
        # the last case pushed needs its control
        last = res[-1]['id'] if res else None
        if last and not last.startswith('ctl_') and last != 'c_plain':
            ctl = b.commit(f'control after {last}', [tip])
            push(tmp, f'{ctl}:refs/heads/{BR}')
            res.append({'id': 'ctl_' + last, 'ref': BR, 'sha': ctl, 'msg': 'control', 't': time.time()})
            tip = ctl
            save(tmp, res)
    else:
        tip = b.commit('we-sk base', [])
    first = not res
    for cid, msg, extra, kind in CASES:
        if cid in done:
            continue
        if kind == 'ff':
            p = tip
            for m in extra:
                p = b.commit(m, [p])
            head = b.commit(msg, [p])
        else:
            side = b.commit(extra[0], [tip])
            head = b.commit(msg, [tip, side])
        push(tmp, f'{head}:refs/heads/{BR}')
        res.append({'id': cid, 'ref': BR, 'sha': head, 'msg': msg, 'first': first, 't': time.time()})
        save(tmp, res)
        first = False
        time.sleep(4)
        if cid != 'c_plain':
            ctl = b.commit(f'control after {cid}', [head])
            push(tmp, f'{ctl}:refs/heads/{BR}')
            res.append({'id': 'ctl_' + cid, 'ref': BR, 'sha': ctl, 'msg': 'control', 't': time.time()})
            save(tmp, res)
            head = ctl
            time.sleep(4)
        tip = head
        print(cid, head[:12], flush=True)
    for cid, ref, msg in SPECIAL:
        if cid in done:
            continue
        head = b.commit(msg, [tip])
        push(tmp, f'{head}:{ref}')
        res.append({'id': cid, 'ref': ref, 'sha': head, 'msg': msg, 't': time.time()})
        save(tmp, res)
        print(cid, head[:12], flush=True)
        time.sleep(4)
    save(tmp, res)


def gh():
    d = json.load(open(OUT))
    for c in d['cases']:
        p = subprocess.run(['gh', 'api', f'repos/{REPO}/actions/runs?head_sha={c["sha"]}&per_page=20',
                            '--jq', '[.workflow_runs[] | {id, event, head_branch, conclusion, status}]'],
                           capture_output=True, text=True)
        runs = json.loads(p.stdout or '[]')
        c.setdefault('gh', []).append({'at': time.time(), 'runs': runs})
    json.dump(d, open(OUT, 'w'), indent=1)
    report()


def report():
    d = json.load(open(OUT))
    for c in d['cases']:
        q = c.get('gh', [])
        counts = ','.join(str(len(x['runs'])) for x in q)
        ids = ' '.join(str(r['id']) for r in (q[-1]['runs'] if q else []))
        print(f"{c['id']:<18} {c['sha'][:10]} runs={counts:<6} {ids}  msg={c['msg']!r}")


if __name__ == '__main__':
    {'pub': pub, 'gh': gh, 'report': report}[sys.argv[1]]()
