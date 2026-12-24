#!/usr/bin/env python3
"""ml_modediff.py <fixture>...: what an lci mode gives other than the default mode."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def n(v): return re.sub(r'fx_ml-[\w-]+?-[0-9a-f]{8}|/work/(default|isolate|par|old|hosted)\b|lci-temp-\d+|slots/[^/"\s]+|(set_env|set_output|add_path|step_summary|save_state)_[0-9_]+|\d{8}T\d{6}Z\S*|lci-[0-9a-f]{12}', '~', str(v))
for f in [a for a in sys.argv[1:] if a[0] != '-']:
    a = json.load(open(f'{R}/out/{f}/ml-default.json'))
    for m in ('isolate', 'par', 'old', 'hosted'):
        p = f'{R}/out/{f}/ml-{m}.json'
        if not os.path.exists(p): continue
        b = json.load(open(p)); c = 0
        if b['error'] and not b['jobs']: print('!!', f, m, str(b['error'])[:500]); continue
        for k, x in a['jobs'].items():
            y = b['jobs'].get(k)
            if not y: print(' ', f, m, k, 'missing'); continue
            if x['conclusion'] != y['conclusion']: print(' ', f, m, k, x['conclusion'], '->', y['conclusion'], y['error'][:300]); c += 1
            for q in sorted(set(x['markers']) | set(y['markers'])):
                if n(x['markers'].get(q)) != n(y['markers'].get(q)): print(' ', f, m, k, q, '\n     def', n(x['markers'].get(q))[:400], '\n     ', m, n(y['markers'].get(q))[:400]); c += 1
        print('==', f, m, 'differences', c)
