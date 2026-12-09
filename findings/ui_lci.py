"""UI helper: compare GitHub's scrubbed step summaries with lci's <step>-summary.md files.

python findings/ui_lci.py <fixture>   (after harness `all`)
GitHub: SCRUB::<case>=<hex> lines of the dumper post step (gh-*.log).
lci: steps[].summary of the newest run in <work>/.git/lci/runs (Windows clone, and WSL clone via \\\\wsl.localhost).
Prints per job/OS: case, GitHub hex, lci hex, and the lci step that holds it; plus "upload aborted" lines.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISTRO = 'Ubuntu-26.04'


def win_path(p):
    if p.startswith('/'):
        return '\\\\wsl.localhost\\' + DISTRO + p.replace('/', '\\')
    return p


def walk(steps, out, prefix=''):
    for s in steps or []:
        out.append((prefix + (s.get('name') or ''), s.get('summary') or '', s.get('log') or '', s.get('number')))
        walk(s.get('steps'), out, prefix + (s.get('name') or '') + ' > ')


def lci_side(fx, side):
    p = os.path.join(ROOT, 'out', fx, side + '.json')
    if not os.path.exists(p):
        return {}
    work = win_path(json.load(open(p, encoding='utf-8'))['work'])
    runs = sorted(glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*')))
    if not runs:
        return {}
    rd = runs[-1]
    res = json.load(open(os.path.join(rd, 'result.json'), encoding='utf-8'))
    jobs = {}
    for job in res.get('jobs', []):
        for leg in job.get('legs') or []:
            rows = []
            walk(leg.get('steps'), rows)
            info = []
            for name, summ, log, num in rows:
                hx = 'NONE'
                if summ:
                    hx = open(os.path.join(rd, summ), 'rb').read()[:200].hex()
                aborted = ''
                lp = os.path.join(rd, log) if log else ''
                if lp and os.path.isfile(lp):
                    t = open(lp, encoding='utf-8', errors='replace').read()
                    aborted = ' | '.join(l.strip()[:160] for l in t.splitlines() if 'upload aborted' in l)
                info.append((name, num, summ, hx, aborted))
            jobs[job['id'] + '/' + leg.get('name', '')] = info
    return jobs


def gh_side(fx):
    marks = {}
    for f in glob.glob(os.path.join(ROOT, 'out', fx, 'gh-*.log')):
        t = open(f, encoding='utf-8', errors='replace').read()
        osn = 'windows' if re.search(r'Image: windows|windows-20\d\d', t) else 'linux'
        d = {}
        for line in t.splitlines():
            line = re.sub(r'^\S+Z ', '', line.rstrip('\r'))
            m = re.match(r'SCRUB::([^=]+)=(.*)$', line)
            if m:
                d[m.group(1)] = m.group(2)
            m = re.match(r'SCRUBCOUNT::(.*)$', line)
            if m:
                d['#count'] = m.group(1)
        if d:
            marks.setdefault(osn, {}).update(d)
    return marks


def main():
    fx = sys.argv[1]
    gh = gh_side(fx)
    for side in ('windows', 'linux'):
        print('=====', side)
        loc = lci_side(fx, side)
        lci_hex = {}
        for job, info in loc.items():
            for name, num, summ, hx, ab in info:
                print(f'  lci {job} #{num} {name!r}: {summ or "-"} {hx[:80]}{" ABORT: " + ab if ab else ""}')
                lci_hex.setdefault(hx, []).append(name)
        for case, hx in sorted((gh.get(side) or {}).items()):
            same = 'MATCH' if hx in lci_hex else 'DIFF'
            if hx == 'NONE':
                same = 'gh-none'
            print(f'  gh {case}: {hx[:100]} -> {same}')


if __name__ == '__main__':
    main()
