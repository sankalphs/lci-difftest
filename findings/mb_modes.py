"""MB: the same timelines (sleeps / 10) in lci with other options, against --parallel 40.   python3 findings/mb_modes.py <fixture> [kinds]"""
import json, os, re, shutil, subprocess, sys
M = os.environ['MBS']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mb_show as S
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, kinds = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'conc,mix,ff').split(',')
d = f'{M}/l/modes-{fx}-{os.getpid()}'
shutil.copytree(f'{R}/fixtures/{fx}', d)
W = d + '/.github/workflows/'
for f in os.listdir(W):
    if not any(k in f for k in kinds): os.remove(W + f); continue
    s = open(W + f).read()
    s = re.sub(r'(sleep |\bs: |secs: "?)(\d+)', lambda m: m[1] + '%g' % (int(m[2]) / 10), s)
    open(W + f, 'w').write(s)
g = ['git', '-C', d, '-c', 'user.name=a', '-c', 'user.email=a@example.invalid']
subprocess.run(g + ['init', '-q']); subprocess.run(g + ['add', '-A']); subprocess.run(g + ['commit', '-qm', 'i'])


def run(*a):
    rc, x, s = S.run(d, *a, t=500); r = x['result']; r = json.load(open(r['log_dir'] + '/result.json'))
    o = {}; gaps = {q['job'].split('/')[0] for q in r.get('gaps') or [] if q.get('job')}
    for j in r['jobs']:
        w = o.setdefault(j['key'].split('/')[0], {})
        for l in j.get('legs') or [{'name': j['id'], 'status': j['status']}]:
            w[l['name']] = (l['status'], ','.join(t['status'][:2] for t in l.get('steps') or []))
        w[j['id'] + ' outputs'] = ({k: v for k, v in (j.get('outputs') or {}).items() if k != 'o'}, j['status'])
    c = {w: next((c for c in ('failure', 'cancelled', 'success') if any(v[0] == c for v in l.values())), '?') for w, l in o.items()}
    print('$', *a, 'exit', rc, '%.0fs' % s, flush=True); return o, c, gaps


base = run('--parallel', '40', '--no-cache')
for a in (['--parallel', '40', '--no-cache'], ['--parallel', '40', '--no-cache', '--isolate'], ['--parallel', '40'], ['--parallel', '40'], ['--parallel', '3', '--no-cache'], ['--parallel', '2', '--no-cache'], ['--no-cache']):
    n = run(*a)
    for w in sorted(base[0]):
        df = [f'{k}: {v} -> {n[0][w].get(k)}' for k, v in base[0][w].items() if n[0][w].get(k) != v and not (n[0][w].get(k) and n[0][w][k][0] == v[0] and '--no-cache' not in a)]
        if df: print('  ', w, base[1][w], '->', n[1][w], 'GAP' if w in n[2] else 'no gap'); [print('       ', x) for x in (df if '3' not in a and '2' not in a and a != ['--no-cache'] else [])]
