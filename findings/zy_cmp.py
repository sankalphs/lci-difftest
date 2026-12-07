"""Compact compare for zy fixtures: python findings/zy_cmp.py <fixture> [side] [job-substring]"""
import json
import re
import sys

fx = sys.argv[1]
sides = [sys.argv[2]] if len(sys.argv) > 2 and sys.argv[2] in ('windows', 'linux') else ['windows', 'linux']
flt = sys.argv[3] if len(sys.argv) > 3 else ''
g = json.load(open(f'out/{fx}/gh.json'))['jobs']


def short(n):
    n = re.sub(r'sankalphs/lci-difftest/\.github/actions/(\w+)@fx/[\w-]+', r'R:\1', n)
    return n.replace('./.github/actions/', 'L:')[:40]


for side in sides:
    loc = json.load(open(f'out/{fx}/{side}.json'))['jobs']
    os_ = 'windows' if side == 'windows' else 'ubuntu'
    for k in sorted(g):
        if os_ not in k or flt not in k:
            continue
        gj, lj = g[k], loc.get(k, {})
        print(f'== {side} {k}: gh={gj["conclusion"]} lci={lj.get("conclusion")}')
        gs = [s for s in gj['steps'] if s[0] not in ('Set up job', 'Complete job', 'Post Run actions/checkout@v4', 'Run actions/checkout@v4')]
        ls = [s for s in lj.get('steps', []) if 'actions/checkout' not in s[0]]
        ls = [s for s in ls if s[0].startswith('Pre ')] + [s for s in ls if not s[0].startswith('Pre ')]
        a = [f'{short(s[0])}={s[1]}' for s in gs]
        b = [f'{short(s[0])}={s[1]}' for s in ls]
        if a != b:
            print('  gh : ' + ' | '.join(a))
            print('  lci: ' + ' | '.join(b))
        gm, lm = gj.get('markers', {}), lj.get('markers', {})
        for m in sorted(set(gm) | set(lm)):
            if gm.get(m) != lm.get(m):
                print(f'  {m}: gh={gm.get(m)!r} lci={lm.get(m)!r}')
