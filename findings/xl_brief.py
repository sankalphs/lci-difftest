"""XL: compact diff per workflow (status, markers, warning sets without Node 20 noise), both OSes.

  python findings/xl_brief.py <fixture> [wf-substring]
"""
import json, re, sys

fx = sys.argv[1]
flt = sys.argv[2] if len(sys.argv) > 2 else ''
d = f'out/{fx}/'
g = json.load(open(d + 'xl-gh.json', encoding='utf-8'))
ACT = re.compile(r'\S*[/\\]\.github[/\\]actions[/\\]')


def norm(ws):
    return [ACT.sub('ACT/', x)[:140] for x in ws if 'Node.js 20 is deprecated' not in x]


res = {}
for side, osn in (('windows', 'windows'), ('linux', 'ubuntu')):
    loc = json.load(open(d + f'xl-{side}.json', encoding='utf-8'))
    for wf in sorted(g):
        if flt not in wf:
            continue
        ga = [x for x in g[wf]['legs'] if osn in x['name']]
        la = [x for x in (loc.get(wf) or {}).get('legs', []) if osn in (x['name'] or '')]
        out = []
        if not ga or not la:
            if ga or la:
                out.append(f'legs gh={len(ga)} lci={len(la)} ghrun={g[wf]["conclusion"]} lcicode={(loc.get(wf) or {}).get("code")}')
            res.setdefault(wf, {})[side] = out
            continue
        a, b = ga[0], la[0]
        st = {'passed': 'success', 'failed': 'failure'}.get(b['status'], b['status'])
        if a['status'] != st:
            out.append(f'status gh={a["status"]} lci={b["status"]} {b.get("error", "")[:100]}')
        for k in sorted(set(a['markers']) | set(b['markers'])):
            if a['markers'].get(k) != b['markers'].get(k):
                out.append(f'M {k}: gh={str(a["markers"].get(k))[:90]!r} lci={str(b["markers"].get(k))[:90]!r}')
        wa, wb = norm(a.get('warns', [])), norm(b.get('warns', []))
        if len([x for x in wa if x.startswith('warning')]) != len([x for x in wb if x.startswith('warning')]) or \
                bool([x for x in wa if x.startswith('error')]) != bool([x for x in wb if x.startswith('error')]):
            out.append(f'W gh={wa[:3]} lci={wb[:3]}')
        res.setdefault(wf, {})[side] = out
for wf, sides in res.items():
    w, l = sides.get('windows', []), sides.get('linux', [])
    if not w and not l:
        continue
    print('==', wf, g[wf]['url'].rsplit('/', 1)[1])
    for x in w:
        print('  ' + ('B ' if x in l else 'W ') + x)
    for x in l:
        if x not in w:
            print('  L ' + x)
