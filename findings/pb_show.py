#!/usr/bin/env python3
"""Print jobs of a fixture side by side: pb_show.py <fixture> [job...]"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(f):
    p = os.path.join(R, 'out', sys.argv[1], f)
    return json.load(open(p)) if os.path.exists(p) else {'jobs': {}}
g, l = load('gh.json'), load('linux.json')
print([r['url'] for r in g.get('runs', [])], 'lci error:', str(l.get('error'))[-600:])
for k in sorted(set(g['jobs']) | set(l['jobs'])):
    if sys.argv[2:] and not any(a in k for a in sys.argv[2:]):
        continue
    a, b = g['jobs'].get(k, {}), l['jobs'].get(k, {})
    print(f"\n## {k}: GH {a.get('conclusion')} | lci {b.get('conclusion')} {b.get('reason', '')} {b.get('error', '')}")
    print('  GH ', [f"{s[0][:28]}={s[1]}" for s in a.get('steps', []) if s[0] not in ('Set up job', 'Complete job')])
    print('  lci', [f"{(s[0] or '')[:28]}={s[1]}" + (f'({s[2]})' if s[2] else '') for s in b.get('steps', [])])
    ma, mb = a.get('markers', {}), b.get('markers', {})
    for m in sorted(set(ma) | set(mb)):
        x, y = ma.get(m), mb.get(m)
        print(f"   {'  ' if x == y else '!!'} {m}: GH {x!r}" + ('' if x == y else f'  lci {y!r}'))
