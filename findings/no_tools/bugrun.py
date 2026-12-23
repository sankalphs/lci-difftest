#!/usr/bin/env python3
"""NO bugrun: bugrun.py <green-fixture> <bug-fixture> [--no-iso]: in one work tree (as a developer has it):
 1 green commit, cache on; 2 the bug uncommitted; 3 the bug committed; 4 the same again; 5 --isolate (cache off).
 Compares each run with the GitHub result of the green / bug fixture (out/<fx>/gh.json)."""
import sys, os, json, subprocess, shutil, time
R = '/path/to/lci-difftest'; sys.path.insert(0, R + '/harness')
import difftest as D, linux_host as L, local as LO
g, b = sys.argv[1:3]
N = '/path/to/work/no'
assert os.environ['DT_HOME'].startswith(N)
w = N + '/work/bug_' + b; env = L.clean_env(); assert not os.path.exists(w), w
m = D.meta(g); br = m['branch']
run = lambda *a, **k: subprocess.run(a, check=True, env=env, **k)
run('git', 'clone', '-q', '--branch', br, D.URL, w)
run('git', '-C', w, 'branch', '--unset-upstream'); run('git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + br)
def gh(fx):
    p = D.out_dir(fx) + '/gh.json'
    for _ in range(200):
        if os.path.exists(p): break
        time.sleep(1)
    return {k: (v['conclusion'], [s[0] for s in v['steps'] if s[1] == 'failure']) for k, v in json.load(open(p))['jobs'].items()}
def lci(tag, fx, *x):
    t = time.time()
    p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', *x], cwd=w, env=env, capture_output=True, text=True, timeout=500)
    e = json.loads(p.stdout); r = e.get('result') or {}; f = json.load(open(r['log_dir'] + '/result.json')); G = gh(fx); o = {}; c = 0
    for j in f['jobs']:
        wf = j['key'].split('/')[0]
        for l in j.get('legs') or [None]:
            q = l or j; n = wf + '/' + (q.get('name') or j.get('name') or j['id']); c += bool(q.get('cached'))
            o[n] = (LO.norm_status(q.get('status')), [s['name'] for s in (q.get('steps') or []) if LO.norm_status(s.get('conclusion') or s.get('status')) == 'failure'], q.get('reason'))
    d = [(k, G.get(k), o.get(k)) for k in sorted(set(G) | set(o)) if G.get(k) != (o.get(k) or (None,) * 3)[:2]]
    ff = [i for i in d if i[1] and i[2] and 'cancelled' in (i[1][0], i[2][0]) and i[1][0] != 'success' and i[2][0] != 'success']; d = [i for i in d if i not in ff]
    if ff: print('     fail-fast order only:', [(i[0], i[1][0], i[2][0]) for i in ff])
    print(f'{b} {tag}: exit {p.returncode} {time.time()-t:.0f}s cached {c}/{len(o)} gaps {len(f.get("gaps", []))}', 'MATCH' if not d else 'DIFF', flush=True)
    for i in d: print('    ', i)
lci('1 green', g)
if '--iso-first' in sys.argv: lci('1b green isolate', g, '--isolate', '--no-cache')
src = R + '/fixtures/' + b
for d, _, fs in os.walk(src):
    for n in fs:
        p = os.path.join(d, n); q = os.path.join(w, os.path.relpath(p, src))
        if n != 'difftest.json' and not os.path.islink(p) and (not os.path.exists(q) or open(p, 'rb').read() != open(q, 'rb').read()): shutil.copyfile(p, q); print('   edit', os.path.relpath(p, src))
for d, _, fs in os.walk(R + '/fixtures/' + g):
    for n in fs:
        r = os.path.relpath(os.path.join(d, n), R + '/fixtures/' + g)
        if not os.path.lexists(src + '/' + r) and os.path.lexists(w + '/' + r): os.remove(w + '/' + r); print('   rm', r)
lci('2 dirty', b)
run('git', '-C', w, 'add', '-u'); run('git', '-C', w, 'commit', '-qm', 'edit')
lci('3 commit', b); lci('4 again', b)
if '--no-iso' not in sys.argv: lci('5 isolate', b, '--isolate', '--no-cache')
