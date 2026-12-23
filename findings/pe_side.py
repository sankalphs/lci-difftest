#!/usr/bin/env python3
"""python3 findings/pe_side.py <fixture>...: each job of lci and GitHub side by side."""
import json, os, sys
for f in sys.argv[1:]:
    d = json.load(open(f'out/{f}/linux.json')) if os.path.exists(f'out/{f}/linux.json') else {'jobs': {}}
    g = json.load(open(f'out/{f}/gh.json'))['jobs']
    print('#', f, d.get('error') and d['error'].get('message') if isinstance(d.get('error'), dict) else d.get('error'))
    for k in sorted(set(d['jobs']) | set(g)):
        a, b = d['jobs'].get(k) or {}, g.get(k) or {}
        print(k, '| lci', a.get('conclusion'), '| gh', b.get('conclusion'))
        for m in sorted(set(a.get('markers') or {}) | set(b.get('markers') or {})):
            x, y = (a.get('markers') or {}).get(m), (b.get('markers') or {}).get(m)
            print('   ', '  ' if x == y else '!!', m, '=', x if x == y else f'lci {x!r} gh {y!r}')
