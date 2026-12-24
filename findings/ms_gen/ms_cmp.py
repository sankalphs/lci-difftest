#!/usr/bin/env python3
"""Compares gh.json with dt/ms/res for the packed fixtures. ms_cmp.py <fixture> [-v]; writes res/cmp-<fixture>.json"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsl, e_inv, e_main, e_state
DT = os.environ['DT']; ROOT = os.environ['ROOT']
SK = re.compile(r'^(Set up job|Complete job|Post .*|Set up runner|Initialize containers|Stop containers|Build .*|Pull .*)$')
fx = sys.argv[1]; G = json.load(open(f'{ROOT}/out/{fx}/gh.json'))['jobs']; out = {}
def sel(jobs, wf, id): return {k.split('/', 1)[1]: v for k, v in jobs.items() if k.startswith(wf + '.yml/') and re.match(id + r'(?![0-9])', k.split('/', 1)[1])}
for e in dsl.ENTRIES:
    if e['fixture'] != fx or e['kind'] != 'job': continue
    g = sel(G, e['wf'], e['id']); r = out[e['id']] = {'gh': {k: [v['conclusion'], v['markers']] for k, v in g.items()}, 'url': [v['url'] for v in g.values()][:2]}
    for mode in ('default', 'isolate', 'hosted'):
        L = {}; msgs = []
        for f in glob.glob(f'{DT}/res/{fx}-{mode}.json') + glob.glob(f'{DT}/res/{fx}-{mode}-{e["wf"]}.json'):
            d = json.load(open(f)); L.update(d['jobs'])
            for w in (d['warnings'] or []):
                if re.search(r'\b' + e['id'] + r'(?![0-9])', w): msgs.append('W: ' + w)
            for x in (d['gaps'] or []):
                s = json.dumps(x)
                if re.search(e['id'] + r'(?![0-9])', s): msgs.append('G: ' + s)
            for x in (d['annotations'] or []):
                if re.search(e['id'] + r'(?![0-9])', x.get('job', '')) and x.get('level') != 'error': msgs.append('A: ' + x.get('message', ''))
        l = sel(L, e['wf'], e['id']); diff = []
        for k in sorted(set(g) | set(l)):
            a, b = g.get(k), l.get(k)
            if not a or not b: diff.append(f'{k}: only on {"GitHub" if a else "lci"} ({(a or {}).get("conclusion") or (b or {}).get("c")})'); continue
            if a['conclusion'] != b['c']: diff.append(f'{k}: GitHub {a["conclusion"]} lci {b["c"]} {b["reason"] or ""} {(b["error"] or "")[:100]}')
            else:
                gs = [s[1] for s in a['steps'] if not SK.match(s[0])]; ls = [s[1] for s in b['steps'] if not SK.match(s[0] or '')]
                if gs != ls: diff.append(f'{k}: steps GitHub {gs} lci {ls}')
            if a['markers'] != b['m']: diff.append(f'{k}: markers GitHub {a["markers"]} lci {b["m"]}')
            if a['exit_codes'] != [s[3] for s in b['steps'] if s[1] == 'failure' and s[3] not in (None, 0, -1)]: diff.append(f'{k}: exit codes GitHub {a["exit_codes"]} lci {[s[3] for s in b["steps"] if s[1] == "failure"]}')
        r[mode] = {'c': {k: v['c'] for k, v in l.items()}, 'diff': diff, 'msgs': msgs}
json.dump(out, open(f'{DT}/res/cmp-{fx}.json', 'w'), indent=1)
T = {e['id']: e['text'] for e in dsl.ENTRIES}; n = 0
for k, v in out.items():
    bad = [m for m in ('default', 'isolate', 'hosted') if v[m]['diff']]
    if not bad: n += 1
    if bad or '-v' in sys.argv:
        print(f'## {k} {T[k]} | GH', {a: b[0] for a, b in v['gh'].items()})
        for m in ('default', 'isolate', 'hosted'):
            if m != 'default' and v[m] == v['default']: print('  ', m, 'same'); continue
            print('  ', m, v[m]['diff'] or 'MATCH', *[x[:230] for x in v[m]['msgs']], sep='\n      ' if v[m]['diff'] or v[m]['msgs'] else ' ')
print(n, 'match in all modes of', len(out))
