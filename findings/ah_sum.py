#!/usr/bin/env python3
"""AH: AH_ROOT=... ah_sum.py <label> <old label> [shape substring]: per shape sim -> label, old -> label, run 1 -> run 2 -> no slot."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_cmp as C  # noqa: E402

R = os.environ['AH_ROOT']
CASE = 'origin/fx/Ah-shapes@7306c20,'


def norm(r):
    for j in r['jobs'].values():
        if 'remotes' in j['m']:
            j['m']['remotes'] = j['m']['remotes'].replace(CASE, '')
    return r


def get(f, m):
    try:
        return norm(json.load(open(f)).get(m) or {'jobs': {}})
    except FileNotFoundError:
        return None


def main():
    lab, old, sub = sys.argv[1], sys.argv[2], (sys.argv[3:] or [''])[0]
    width = int(os.environ.get('W', '330'))
    for f in sorted(glob.glob(f'{R}/res/{lab}/*.json'), key=os.path.getmtime):
        d = json.load(open(f)); k = d['shape']
        if sub not in k:
            continue
        ev = 'tag' if 'event=tag' in k else 'push'
        sim = get(f'{R}/sim/{ev}-{"no" if "pushed=" in k else "yes"}.json', 'sim') if not (ev == 'tag' and 'pushed=' in k) else None
        print('####', k, d.get('make', ''))
        for m in ('iso', 'hosted'):
            if m not in d:
                continue
            now = norm(d[m])
            if d[m].get('error'):
                print('  ERROR', str(d[m]['error'])[:300])
            o = get(f.replace(f'/{lab}/', f'/{old}/'), m)
            parts = [('sim', sim, now), ('old', o, now)]
            if m == 'iso':
                parts += [('run2', now, norm(d['iso2'])), ('noslot', now, norm(d['iso0']))]
            for n, a, b in parts:
                if a is None or b is None:
                    print('  ', n, 'not there'); continue
                for l in C.grouped(C.diff(a, b)):
                    print(f'  {m} {n}:', l.strip()[:width] + ('' if len(l) <= width else ' .. ' + l[-70:]))
        w = {str(x)[:200] for m in d if isinstance(d[m], dict) for x in (d[m].get('warnings') or [])}
        gp = {str(x)[:200] for m in d if isinstance(d[m], dict) for x in (d[m].get('gaps') or [])}
        for x in sorted(w):
            print('  warning:', x)
        for x in sorted(gp):
            print('  gap:', x)


main()
