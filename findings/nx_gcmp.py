"""NX: compare a generated fixture (nx_gen.py): leg values are cut from job names (#886), the jobs.* list is optional.
   python3 findings/nx_gcmp.py <fixture>... [-s]     -s: keep the jobs.* list of the `r` output"""
import collections, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = '-s' in sys.argv


def val(v):
    if v.startswith('{'):
        try: d = json.loads(v)
        except ValueError: return v
        for k, (r, o) in d.items():
            if 'r' in o and not KEEP: o['r'] = ' '.join(o['r'].split(' ')[:2])
        return json.dumps(d)
    return v


def side(jobs, lci):
    out = collections.defaultdict(list)
    for k, j in jobs.items():
        n = re.sub(r' \(\d\)$', '', k)
        if not j['steps'] and lci and any(q != k and q.startswith(k + ' ') for q in jobs): continue
        out[n].append(j['conclusion'] + ''.join(f' [{a}={val(b)}]' for a, b in sorted(j['markers'].items())))
    return {k: sorted(set(v)) for k, v in out.items()}


for fx in [a for a in sys.argv[1:] if a != '-s']:
    g, l = (json.load(open(f'{ROOT}/out/{fx}/{s}.json')) for s in ('gh', 'linux'))
    a, b = side(g['jobs'], False), side(l['jobs'], True)
    runs = {os.path.basename(r['path']): r['html_url'] if 'html_url' in r else r['url'] for r in g['runs']}
    print('=====', fx, len(a), 'jobs')
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if x is None and y in (['skipped'],) or x == y: continue
        # local.py keeps one of the legs that have the same name: its value must be one of GitHub's
        if x and y and all(q in x for q in y): continue
        print(f'* {k}  {runs.get(k.split("/")[0])}\n     GH  {x}\n     lci {y}')
