#!/usr/bin/env python3
"""Compare a setup-* set of mo_gen.py: mo_csu.py <fixture> <tag> [what ...]  (tool versions and tool paths are normalized)."""
import collections, glob, json, os, re, sys
fx, tag = sys.argv[1:3]
only = sys.argv[3:]
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', fx)
rows = json.load(open(os.path.join(os.path.dirname(R), '..', 'findings', 'mo_rows', fx[3:] + '.json')))['rows']


def norm(v):
    v = re.sub(r'"(H|WS|T|/)([^"]*/(node|go|python|python3|java|bin|x64|uv|uvx|bun|[\d.]+[^/"]*))"', '"TOOLPATH"', v)
    v = re.sub(r'=(/|H/)\S*?(;|$)', r'=PATH\2', v)
    v = re.sub(r'\b(\d+)\.(\d+)\.\d+([-+][\w.+-]+)?', r'\1.\2.P', v)
    v = re.sub(r'"hash|HASH', 'HASH', v)
    return v


def msgs_gh():
    out = collections.defaultdict(list)
    for f in glob.glob(R + '/gh-*.log'):
        cur = []
        for l in open(f, errors='replace'):
            s = l[29:].rstrip()
            m = re.match(r'DIFF::(\w+)\.outcome', s)
            if m:
                out[m[1]], cur = cur, []
            m = re.match(r'##\[(warning|error)\](.*)', s)
            if m and not m[2].startswith('Unexpected input') and 'has been dep' not in m[2]:
                cur.append(m[1][0] + ':' + m[2])
    return out


g, l, lm = {}, {}, collections.defaultdict(list)
for j in json.load(open(R + '/gh.json'))['jobs'].values():
    g.update(j['markers'])
for j in json.load(open(f'{R}/{tag}.json'))['jobs'].values():
    l.update(j['markers'])
    for s in j['steps']:
        for m in re.finditer(r'^##\[(warning|error)\](.*)', s['log'], re.M):
            if 'Unexpected input' not in m[2]:
                lm[s['name']].append(m[1][0] + ':' + m[2])
        if s['error'] and not lm[s['name']]:
            lm[s['name']].append('e:' + s['error'])
gm = msgs_gh()
grp = collections.defaultdict(list)
for c in rows:
    for w in ('outcome', 'out', 'env', 'unset', 'npath', 'tool', 'x', 'msg'):
        if only and w not in only:
            continue
        a, b = (' | '.join(x.get(c, [])) for x in (gm, lm)) if w == 'msg' else (norm(x.get(f'{c}.{w}') or '') for x in (g, l))
        if a != b:
            grp[w, a, b].append(c)
print(len(rows), 'cases', len(grp), 'groups')
for (w, a, b), cs in sorted(grp.items(), key=lambda x: (x[0][0], -len(x[1]))):
    r0 = [rows[c] for c in cs]
    com = {k: v for k, v in r0[0].items() if all(r.get(k) == v for r in r0)}
    print(f'\n[{w}] x{len(cs)} {" ".join(cs[:7])}\n  GH {a[:420]}\n  LC {b[:420]}\n  common {com}')
