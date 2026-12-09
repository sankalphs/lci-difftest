#!/usr/bin/env python3
"""UB: map closed sankalphs/lci issues to their minimal difftest fixtures.

Usage: ub_map.py <closed.json>  -> prints JSON lines {issue, key, fixtures:[...]} to stdout.
A fixture qualifies when fixtures/<fx>, out/<fx>/meta.json and out/<fx>/gh.json exist.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'vm-nodefork2', 'vm-noderun', 'vm-race', 'vv-subssh', 'zw-cache'}


def ok(fx):
    return (fx not in SKIP and os.path.isdir(os.path.join(ROOT, 'fixtures', fx))
            and os.path.exists(os.path.join(ROOT, 'out', fx, 'gh.json'))
            and os.path.exists(os.path.join(ROOT, 'out', fx, 'meta.json')))


def section(prefix, num):
    p = os.path.join(ROOT, 'findings', prefix + '.md')
    if not os.path.exists(p):
        return ''
    text = open(p, encoding='utf-8', errors='replace').read()
    m = re.search(r'^##+ (?:F)?' + str(num) + r'[.:)]? .*?(?=^##+ |\Z)', text, re.M | re.S)
    return m.group(0) if m else ''


def main():
    closed = json.load(open(sys.argv[1], encoding='utf-8'))
    filed = json.load(open(os.path.join(ROOT, 'findings', 'filed.json'), encoding='utf-8'))
    inv = {}
    for k, v in filed.items():
        if '/sankalphs/lci/issues/' in v:
            inv.setdefault(int(v.rsplit('/', 1)[1]), []).append(k)
    names = set(os.listdir(os.path.join(ROOT, 'fixtures')))
    tok = re.compile(r'[a-z][a-z0-9]*-[a-z0-9][a-z0-9-]*[a-z0-9]')
    for it in sorted(closed, key=lambda x: x['number']):
        n = it['number']
        fxs = []
        for key in inv.get(n, []):
            m = re.match(r'([a-z]+)(\d+)', key)
            sec = section(m.group(1), m.group(2)) if m else ''
            for t in tok.findall(sec):
                if t in names and t not in fxs and ok(t):
                    fxs.append(t)
        fxs.sort(key=lambda f: ('min' not in f, f))
        print(json.dumps({'issue': n, 'key': inv.get(n), 'title': it['title'][:90], 'fixtures': fxs}))


if __name__ == '__main__':
    main()
