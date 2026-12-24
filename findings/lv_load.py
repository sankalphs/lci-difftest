#!/usr/bin/env python3
"""LV: loader check of the blocks of lv_docs.py. lv_load.py <blocks.json> <work dir> <out.json> [lci]
One repository per block (the block is .github/workflows/w.yml or a local action); `lci plan --json` for the event of the file."""
import json, os, subprocess, sys, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import linux_host as L  # noqa: E402
import yaml
blocks, work, out = sys.argv[1:4]; LCI = os.environ['LCI'] if len(sys.argv) < 5 else sys.argv[4]
env = L.clean_env()
CALL = 'on: workflow_call\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n'


def one(b):
    d = f'{work}/{b["hash"]}'; os.makedirs(d + '/.github/workflows', exist_ok=True); t = b['text']; ev = 'push'
    if b['kind'].startswith('action'):
        os.makedirs(d + '/act', exist_ok=True); open(d + '/act/action.yml', 'w').write(t)
        t = 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v6\n      - uses: ./act\n'
    open(d + '/.github/workflows/w.yml', 'w').write(t)
    try:
        on = yaml.load(t, yaml.BaseLoader).get('on'); on = [on] if isinstance(on, str) else list(on)
    except Exception: on = ['push']
    if 'push' not in on:
        for e in on:
            if e in ('pull_request', 'workflow_dispatch', 'schedule', 'release', 'issues', 'issue_comment', 'label', 'milestone', 'pull_request_review', 'create', 'delete', 'watch'): ev = e; break
    g = lambda *a: subprocess.run(['git', '-C', d, *a], env=env, check=True, capture_output=True)
    if not os.path.exists(d + '/.git'):
        g('init', '-q', '-b', 'main'); g('add', '-A'); g('commit', '-qm', 'x'); g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
    p = subprocess.run([LCI, 'plan', '--json', '--event', ev], cwd=d, env=env, capture_output=True, text=True, timeout=120)
    try: r = json.loads(p.stdout)
    except ValueError: r = {'bad': p.stdout[-300:] + p.stderr[-500:]}
    return dict(hash=b['hash'], event=ev, exit=p.returncode, r=r)


B = [b for b in json.load(open(blocks)) if b['kind'] not in ('other', 'unparsed', 'broken')]
with cf.ThreadPoolExecutor(2) as ex: R = list(ex.map(one, B))
json.dump(R, open(out, 'w'), indent=1)
