#!/usr/bin/env python3
"""VP compare: markers of out/<fixture> (gh.json, windows.json, linux.json) per case id, with the case text.

  python findings/vp_cmp.py <fixture> <cases.json> [--all]

Prints one line per case that differs (GitHub value, lci Windows, lci Linux), grouped by case group.
GitHub windows-latest is compared with lci Windows, ubuntu-latest with lci Linux (WSL).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def jobs(path):
    if not os.path.exists(path):
        return {}
    return json.load(open(path, encoding='utf-8')).get('jobs', {})


def pick(js, word):
    out = {}
    for name, j in js.items():
        if word in name and j.get('markers'):
            out.update(j['markers'])
    return out


def main():
    fx, cpath = sys.argv[1], sys.argv[2]
    show_all = '--all' in sys.argv
    cases = json.load(open(cpath, encoding='utf-8'))
    out = os.path.join(ROOT, 'out', fx)
    gh = jobs(os.path.join(out, 'gh.json'))
    ghw, ghl = pick(gh, 'windows'), pick(gh, 'ubuntu')
    lw = pick(jobs(os.path.join(out, 'windows.json')), 'windows')
    ll = pick(jobs(os.path.join(out, 'linux.json')), 'ubuntu')
    print(f'markers: gh win {len(ghw)} gh linux {len(ghl)} lci win {len(lw)} lci linux {len(ll)}')
    keys = set(ghw) | set(ghl) | set(lw) | set(ll)
    extra = sorted(k for k in keys if k not in cases)
    rows = []
    nw = nl = 0
    for cid, (group, expr) in sorted(cases.items(), key=lambda kv: (kv[1][0], kv[0])):
        a, b, c, d = ghw.get(cid), lw.get(cid), ghl.get(cid), ll.get(cid)
        dw, dl = a != b, c != d
        nw += dw
        nl += dl
        if dw or dl or show_all:
            flag = ('W' if dw else '-') + ('L' if dl else '-')
            rows.append(f'{flag} {group:12} {cid} gh={a}|{c} lci={b}|{d} :: {expr}')
    for k in extra:
        a, b, c, d = ghw.get(k), lw.get(k), ghl.get(k), ll.get(k)
        if a != b or c != d or show_all:
            rows.append(f'{"W" if a != b else "-"}{"L" if c != d else "-"} {"(extra)":12} {k} gh={a}|{c} lci={b}|{d}')
    print(f'diffs: windows {nw} linux {nl} of {len(cases)} cases')
    print('\n'.join(rows))


if __name__ == '__main__':
    main()
