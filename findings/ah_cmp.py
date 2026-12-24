#!/usr/bin/env python3
"""AH: compare results of ah_shapes.py. ah_cmp.py <file.json>:<mode> <file.json>:<mode> [fact,fact (only these)]"""
import json, sys


def load(a):
    f, _, m = a.rpartition(':')
    return json.load(open(f)).get(m) or {'jobs': {}}


def diff(a, b, only=None, skip=()):
    out = []
    for j in sorted(set(a['jobs']) | set(b['jobs'])):
        x, y = a['jobs'].get(j), b['jobs'].get(j)
        if not x or not y:
            out.append((j, 'job', bool(x), bool(y))); continue
        if x['c'] != y['c']:
            out.append((j, 'status', x['c'], y['c'] + ' ' + ' '.join(y['err'])[:460] + '|' + ' '.join(x['err'])[:460])); continue
        for k in sorted(set(x['m']) | set(y['m'])):
            if k in skip or (only and k not in only):
                continue
            if x['m'].get(k) != y['m'].get(k):
                out.append((j, k, x['m'].get(k), y['m'].get(k)))
    return out


def grouped(d):
    g = {}
    for j, k, x, y in d:
        g.setdefault((k, str(x), str(y)), []).append(j)
    return [f'  {k}: {x!r} -> {y!r}  [{",".join(js)}]' for (k, x, y), js in g.items()]


if __name__ == '__main__':
    print('\n'.join(grouped(diff(load(sys.argv[1]), load(sys.argv[2]), sys.argv[3].split(',') if len(sys.argv) > 3 else None))))
