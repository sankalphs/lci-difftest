"""Scan GitHub and lci logs of fixture uy-mask for raw (unmasked) secret values. Prints only tags and counts.

Usage: python findings/uy_scan.py [fixture]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FX = sys.argv[1] if len(sys.argv) > 1 else 'uy-mask'
sys.path.insert(0, os.path.join(ROOT, 'fixtures', 'uy-mask'))
import uy_emit  # noqa: E402

SEC = uy_emit.secrets()
L = SEC['L']
NEEDLES = {'S1': SEC['S1'], 'Lhead': L[:30], 'Lmid': L[35000:35030], 'Ltail': L[-30:],
           'ML1': SEC['ML1'], 'ML2': SEC['ML2']}
MANY = re.compile(r'uyM\d{4}[0-9a-f]{10}')
TAG = re.compile(r'(UY[A-Z]+\d*):')


def scan(text):
    res = {}
    for line in text.splitlines():
        m = TAG.search(line[:80])
        if not m or line.lstrip().startswith(('##[group]', 'Run ')):
            continue
        tag = m.group(1)
        raw = [k for k, v in NEEDLES.items() if v in line]
        if tag.startswith('UYM') and tag != 'UYML':
            raw += ['many'] if MANY.search(line) else []
            tag = 'UYM*'
        r = res.setdefault(tag, {'lines': 0, 'raw': set(), 'stars': 0})
        r['lines'] += 1
        r['raw'].update(raw)
        r['stars'] += line.count('***')
    return {k: '%d lines, stars=%d, RAW=%s' % (v['lines'], v['stars'], ','.join(sorted(v['raw'])) or '-')
            for k, v in sorted(res.items())}


def lci_logs(side):
    p = os.path.join(ROOT, 'out', FX, side + '.json')
    if not os.path.exists(p):
        return {}
    work = json.load(open(p, encoding='utf-8'))['work']
    if side == 'linux':
        work = r'\\wsl.localhost\Ubuntu-26.04' + work.replace('/', '\\')
    runs = sorted(glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*')), key=os.path.getmtime)
    if not runs:
        return {}
    out = {}
    for f in glob.glob(os.path.join(runs[-1], '**', '*.log'), recursive=True):
        out[os.path.relpath(f, runs[-1])] = open(f, encoding='utf-8', errors='replace').read()
    return out


def main():
    gh = json.load(open(os.path.join(ROOT, 'out', FX, 'gh.json'), encoding='utf-8'))
    for key, j in sorted(gh['jobs'].items()):
        jid = j['url'].rstrip('/').split('/')[-1]
        p = os.path.join(ROOT, 'out', FX, 'gh-%s.log' % jid)
        if os.path.exists(p):
            for tag, s in scan(open(p, encoding='utf-8', errors='replace').read()).items():
                print('gh', key, tag, s)
    for side in ('windows', 'linux'):
        for rel, text in sorted(lci_logs(side).items()):
            for tag, s in scan(text).items():
                print(side, rel, tag, s)


if __name__ == '__main__':
    main()
