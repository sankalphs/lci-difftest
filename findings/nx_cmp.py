"""NX: compare out/<fx>/gh.json and linux.json per workflow file.   python3 findings/nx_cmp.py <fixture>... [-v]
The row of a caller, which only lci lists, is left out. -v prints every job, not only the differences."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def show(j):
    return '-' if j is None else j['conclusion'] + (' ' + j['reason'] if j.get('reason') else '') + ''.join(f' [{k}={v}]' for k, v in sorted(j['markers'].items()))


def cmp(fx, verbose):
    d = f'{ROOT}/out/{fx}/'
    g, l = json.load(open(d + 'gh.json')), json.load(open(d + 'linux.json'))
    runs = {os.path.basename(r['path']): r for r in g['runs']}
    gj, lj = g['jobs'], l['jobs']
    names = set(gj) | set(lj)
    print('=====', fx, 'lci exit', l['exit'], 'error', json.dumps(l.get('error'))[:600], 'gaps', len(l.get('gaps') or []))
    for wf in sorted({k.split('/')[0] for k in names} | set(runs)):
        rows, n = [], 0
        for k in sorted(x for x in names if x.startswith(wf + '/')):
            a, b = gj.get(k), lj.get(k)
            if a is None and b and not b['steps'] and any(q != k and q.startswith(k + ' / ') for q in names):
                continue
            if a is None and b and any(q.startswith(k + ' ') for q in gj) and not b['steps']:
                continue
            same = a and b and a['conclusion'] == b['conclusion'] and a['markers'] == b['markers']
            n += not same
            if not same or verbose:
                rows.append(f"   {' ' if same else '*'} {k[len(wf) + 1:]}\n        GH  {show(a)}\n        lci {show(b)}" if not same else f'     {k[len(wf) + 1:]}: {show(a)}')
        r = runs.get(wf)
        print(f"-- {wf}: {'SAME' if not n else str(n) + ' DIFF'}   GH {r and r['conclusion']} {r and r['url']}")
        print('\n'.join(rows)) if rows else None


if __name__ == '__main__':
    for fx in [a for a in sys.argv[1:] if a != '-v']:
        cmp(fx, '-v' in sys.argv)
