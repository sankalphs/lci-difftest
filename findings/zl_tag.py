#!/usr/bin/env python3
"""Push only a tag (fresh commit, no branch) for fixtures/zl-tag, collect GitHub runs, then `lci plan --json --tag`.
Run from D:\\Coding\\lci-difftest: python findings/zl_tag.py
"""
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as d  # noqa: E402
import u_pub as u  # noqa: E402
import zl_pub as z  # noqa: E402

name = 'zl-tag'
tag = f'zl-tag-{int(time.time())}'
tmp, shas = z.build(name, z.zcfg(name))
sha = shas['A']
u.push(tmp, f'{sha}:refs/tags/{tag}')
shutil.rmtree(tmp, ignore_errors=True)
json.dump({'name': name, 'branch': tag, 'sha': sha, 'pushed': time.time(), 'tag': tag},
          open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
print('pushed tag', tag, sha)
d.gh(name)
g = json.load(open(os.path.join(d.out_dir(name), 'gh.json'), encoding='utf-8'))
print('GitHub ran:', sorted({k.split('.yml')[0] for k in g['jobs']}), [r['url'] for r in g['runs']])
work = tempfile.mkdtemp(prefix='zltag-')
subprocess.run(['git', 'clone', '-q', '--no-checkout', d.URL, work], check=True)
subprocess.run(['git', '-C', work, 'fetch', '-q', 'origin', f'refs/tags/{tag}:refs/tags/{tag}'], check=True)
subprocess.run(['git', '-C', work, 'checkout', '-q', tag], check=True)
p = subprocess.run(['lci', 'plan', '--json', '--tag', tag], cwd=work, capture_output=True, text=True, encoding='utf-8')
try:
    r = json.loads(p.stdout)
    res = r.get('result') or {}
    for w in res.get('workflows', []):
        print('lci', w.get('file'), w.get('filter'), w.get('notes'), w.get('selected', w.get('run')))
    if r.get('error'):
        print('lci error', r['error'])
except Exception:
    print('lci raw', p.stdout[-1500:], p.stderr[-800:])
