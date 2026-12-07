"""XI triage: diffs per case with known classes filtered.

  python findings/xi_triage.py <fixture> [windows|linux]

Known and filtered: strategy.max-parallel 0 (#34); leg names that differ only where a value is
an object/array (#38) or empty/null (#80). Prints the spec of each case with a remaining diff.
"""
import glob, json, os, sys
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_tool  # noqa: E402

name = sys.argv[1]
side = sys.argv[2] if len(sys.argv) > 2 else 'windows'
d = xi_tool.out(name)
ghr = json.load(open(os.path.join(d, 'xi-gh.json'), encoding='utf-8'))
loc = json.load(open(os.path.join(d, f'xi-{side}.json'), encoding='utf-8'))
spec = {}
for f in glob.glob(os.path.join(xi_tool.ROOT, 'fixtures', name, '.github', 'workflows', '*.yml')):
    y = yaml.safe_load(open(f, encoding='utf-8'))
    for k, v in y['jobs'].items():
        spec[k] = v['strategy']


def name_known(gn, ln, matrix):
    m = json.loads(matrix) if matrix and matrix[0] == '{' else {}
    odd = any(isinstance(v, (dict, list)) or v in ('', None) for v in m.values())
    return odd


counts = {'s_maxpar': 0, 'name38_80': 0, 'other': 0}
for wf in sorted(set(ghr) | set(loc)):
    g, l = ghr.get(wf), loc.get(wf)
    if not g or not l:
        print('MISSING', wf)
        continue
    gc, gb = xi_tool.legmap(g['legs'])
    lc, lb = xi_tool.legmap(l['legs'])
    if not g['legs'] or l['code']:
        if bool(g['legs']) == bool(l['code']) or (not g['legs'] and not l['code']):
            print(f'{wf}: GitHub legs={len(g["legs"])} err={g.get("error", "")[:160]!r} | lci code={l["code"]} '
                  f'{l["error"][:120]!r} legs={[(x["name"], x["status"]) for x in l["legs"]]}')
    for case in sorted(set(gc) | set(lc) | set(gb) | set(lb)):
        out = []
        if sorted(gb.get(case, [])) != sorted(lb.get(case, [])):
            out.append(f'unmarked GitHub={gb.get(case)} lci={lb.get(case)}')
        a, b = gc.get(case, {}), lc.get(case, {})
        for i in sorted(set(a) | set(b)):
            xs, ys = a.get(i), b.get(i)
            if xs is None or ys is None or len(xs) != 1 or len(ys) != 1:
                out.append(f'{i}: GitHub={xs} lci={ys}')
                continue
            x, y = xs[0], ys[0]
            if x == y:
                continue
            if case.endswith('_s'):
                gx, ly = json.loads(x[1]), json.loads(y[1])
                gx.pop('max-parallel', None), ly.pop('max-parallel', None)
                if gx == ly and x[3] == y[3]:
                    counts['s_maxpar'] += 1
                    continue
            if x[0] == y[0] and x[1] == y[1] and x[3] == y[3] and x[2] != y[2] and name_known(x[2], y[2], x[1]):
                counts['name38_80'] += 1
                continue
            parts = [f'{lbl} G={xv!r} L={yv!r}' for lbl, xv, yv in zip(('total', 'matrix', 'name', 'status'), x, y)
                     if xv != yv]
            out.append(f'{i}: ' + '; '.join(parts))
        if out:
            counts['other'] += 1
            base = case.split('_')[0]
            print(f'== {wf} {case}  spec={json.dumps(spec.get(base, {}).get("matrix"), ensure_ascii=False)[:400]}')
            for o in out:
                print('   ', o[:400])
print(counts)
