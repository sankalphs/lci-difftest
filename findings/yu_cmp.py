"""Compare out/<fx>/gh-yu.json (from yu_ghlogs.py) with windows.json / linux.json markers.
Usage: python findings/yu_cmp.py <fixture> [...]. Prints only differences per job."""
import json, os, sys

for fx in sys.argv[1:]:
    d = os.path.join('out', fx)
    gh = []
    for f in sorted(os.listdir(d)):
        if f.startswith('gh-') and f.endswith('.json'):
            gh += json.load(open(os.path.join(d, f), encoding='utf-8'))
    ghj = {g['name']: g for g in gh}
    print('=====', fx)
    for host, osname in (('windows', 'windows'), ('linux', 'ubuntu')):
        p = os.path.join(d, host + '.json')
        if not os.path.exists(p):
            print(' ', host, 'missing')
            continue
        lj = json.load(open(p, encoding='utf-8'))['jobs']
        for name, j in lj.items():
            if j['conclusion'] == 'skipped' and 'os-mismatch' in j.get('reason', ''):
                continue
            short = name.split('/', 1)[1]
            g = ghj.get(short)
            if g is None:
                print(f'  [{host}] {short}: no GitHub job (lci {j["conclusion"]})')
                continue
            diffs = []
            if g['conclusion'] != j['conclusion']:
                diffs.append(f'conclusion gh={g["conclusion"]} lci={j["conclusion"]}')
            keys = set(g['markers']) | set(j['markers'])
            for k in sorted(keys):
                gv, lv = g['markers'].get(k), j['markers'].get(k)
                if gv != lv:
                    diffs.append(f'{k}: gh={str(gv)[:120]!r} lci={str(lv)[:120]!r}')
            print(f'  [{host}] {short}: ' + ('MATCH' if not diffs else ''))
            for x in diffs:
                print('      ', x)
