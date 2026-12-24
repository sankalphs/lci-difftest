#!/usr/bin/env python3
"""mw_loop.py <red fixture> <repaired fixture> [--isolate]  the repair loop at scale: run ms-cat-main (red), replace the tree by mw-fix1 (repairs, some with a second hidden mistake), commit,
`lci run --failed`, `lci run`; compares each job with the GitHub run of mw-fix1 ($MW/gh/' + B + '.json) and with a run of a fresh clone."""
import json, os, shutil, subprocess, sys
import mw_run as M


def digest(d):
    ld = (d.get('result') or {}).get('log_dir'); full = json.load(open(ld + '/result.json')); out = {}
    ann = {}
    for a in full.get('annotations') or []: ann.setdefault((a['job'], a['leg']), []).append((a['step'], a['level'], a['message'][:160]))
    for j in full['jobs']:
        for l in j.get('legs') or [{'name': j['name'], 'status': j['status'], 'reason': j['reason'], 'steps': [], 'index': 0}]:
            st = [(s['name'], s['conclusion'], s['exit_code'], (s['error'] or '')[:160]) for s in l.get('steps') or []]
            out[j['key'].split('/')[0] + '/' + l['name']] = {'c': l['status'], 'r': l['reason'], 'steps': st, 'ann': sorted(ann.get((j['key'], l['index']), []))}
    return out, full


def main(A, B, *mode):
    G = json.load(open(M.MW + '/gh/' + B + '.json'))['jobs']; e = M.env()
    w = M.clone(A, e); f = M.clone(B, e); mode = list(mode); R = {}
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=e, capture_output=True, text=True).stdout
    def go(tag, d, *a):
        p = M.run(d, e, ['run', '--json'] + list(a) + mode)
        try: j = json.loads(p.stdout)
        except ValueError: print(tag, p.stdout[-400:], p.stderr[-400:]); raise
        if not (j.get('result') or {}).get('log_dir'): print(tag, p.returncode, p.stdout[:600]); return {}
        R[tag], full = digest(j); print(tag, 'exit', p.returncode, j.get('error') and j['error']['message'], 'failures', [(x['job'], x['step']) for x in j['result']['failures']], 'omitted', j['result']['failures_omitted']); return R[tag]
    go('red', w)
    if not mode: g('checkout', '-q', '-f', '-B', 'fx/' + A, 'HEAD'); g('clean', '-fdq')
    g('rm', '-rqf', '.')
    for d, _, fs in os.walk(f):
        if '/.git' in d and '/.github' not in d: continue
        for x in fs:
            s = d + '/' + x; t = w + s[len(f):]; os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(s, t, follow_symlinks=False)
    g('add', '-A'); g('commit', '-qm', 'repair')
    go('failed', w, '--failed'); go('full', w); go('again', w); go('fresh', f, '--no-cache')
    json.dump(R, open(f'{M.MW}/res/loop-{A}{"-".join(mode)}.json', 'w'), indent=1)
    for k, v in sorted(G.items()):
        gc = v['c']
        for t in ('failed', 'full', 'again', 'fresh'):
            l = R.get(t, {}).get(k)
            if l is None: print('MISSING', t, k); continue
            if l['c'] != gc and not (t == 'failed' and l['c'] == 'skipped'): print('DIFF', t, k, 'GH', gc, 'lci', l['c'], l['r'])
            fr = R['fresh'].get(k)
            if t in ('full', 'again') and fr and fr['c'] == 'failure' and (l['steps'] != fr['steps'] or l['ann'] != fr['ann']): print('OTHER', t, k, '\n   ', l, '\n   ', fr)
    print({t: {c: sum(1 for x in R[t].values() if x['c'] == c) for c in {x['c'] for x in R[t].values()}} for t in R})


if __name__ == '__main__': main(*sys.argv[1:])
