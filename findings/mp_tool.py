#!/usr/bin/env python3
"""Driver of the mp fixtures. mp_tool.py run|lci|logs|modes <fixture>...
run: publish, lci (one at a time), GitHub, compare, annotations. lci: only lci and compare. logs: lines that only one side's job log has.
Set DT_HOME and DIFFTEST_WORK as for harness/linux_host.py."""
import collections, glob, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
H = [sys.executable, os.path.join(ROOT, 'harness', 'linux_host.py')]
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?')
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def canon(l, ws):
    l = ANSI.sub('', l).replace('/home/runner/work/lci-difftest/lci-difftest', 'WS').replace(ws, 'WS')
    l = re.sub(r'/[^ :\'"]*/(_temp|temp)/[^ \'"]*', 'TMP', l)
    m = re.match(r'^\s*::(error|warning|notice|debug|group|endgroup)[^:]*::(.*)$', l)
    if m:
        l = '##[' + m.group(1) + ']' + m.group(2).replace('%0D', '\r').replace('%0A', '\n').replace('%25', '%')
    return l.rstrip()


def logs(n):
    d = os.path.join(ROOT, 'out', n)
    g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
    runs = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
    base = os.path.dirname(runs[-1])
    res = json.load(open(runs[-1]))
    legs = {j['key'].split('/')[0] + '/' + x['name']: x for j in res['jobs'] for x in j.get('legs') or []}
    for k, j in g['jobs'].items():
        if k not in legs:
            continue
        raw = open(f"{d}/gh-{j['url'].split('/')[-1]}.log", encoding='utf-8').read().split('\n')
        raw = [TS.sub('', x) for x in raw]
        co = [i for i, x in enumerate(raw) if x.startswith('##[group]Run ')]
        if len(co) > 1 and 'actions/checkout' in raw[co[0]]:
            raw = raw[co[1]:]
        end = [i for i, x in enumerate(raw) if x.startswith(('Cleaning up orphan', 'http.https://github.com/.extraheader'))]
        raw = raw[:end[0]] if end else raw
        # drop the header block of each step (##[group]Run ... ##[endgroup])
        a, skip = [], False
        for x in raw:
            if x.startswith('##[group]Run '):
                skip = True
                continue
            if skip:
                skip = not x.startswith('##[endgroup]')
                continue
            a += canon(x, '\0').split('\n')
        b = []
        for s in legs[k].get('steps') or []:
            p = os.path.join(base, s.get('log') or 'x')
            if os.path.isfile(p):
                b += [y for x in open(p, encoding='utf-8', errors='replace').read().split('\n') for y in canon(x, l['work']).split('\n')]
        A, B = collections.Counter(a), collections.Counter(b)
        print('##', n, k)
        for x in dict.fromkeys(a):
            if A[x] > B[x] and x and not re.match(r'^(DIFF::|Cleaning up|Post job cleanup|Complete job|\[command\]|##\[(end)?group\])', x):
                print('  G', x[:220])
        for x in dict.fromkeys(b):
            if B[x] > A[x] and x and not re.match(r'^(DIFF::|checkout: |\[command\]|##\[(end)?group\]|.*running with node .* from the lci tool cache)', x):
                print('  L', x[:220])


def ann(n):
    sys.path.insert(0, HERE)
    import o_annot_cmp as O
    d = os.path.join(ROOT, 'out', n)
    g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
    runs = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
    if not runs:
        return
    la, no = O.lci_ann(json.load(open(runs[-1]))), re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))')

    def norm(x):
        t = x[1].replace('/home/runner/work/lci-difftest/lci-difftest', 'WS').replace(l['work'], 'WS')
        t = re.sub(r'/[^ ]*/lci-slots/\w+/w/[^/]*|/[^ ]*/_lci_run/[^/]*/w/[^/]*', 'WS', t)
        return (x[0], t) + tuple(x[2:] if x[3] else x[2:4]) + (() if x[3] else (0, 0, 0, 0))
    for k, j in sorted(g['jobs'].items()):
        if j['conclusion'] == 'skipped':
            continue
        ga = [norm(x) for x in O.gh_ann(j['url'].split('/')[-1]) if not no.match(x[1])]
        ll = [norm(x) for x in la.get(k, []) if not no.match(x[1])]
        for x in list(ga):
            if x in ll:
                ll.remove(x)
                ga.remove(x)
        for x in ga:
            print('   ann G', k, tuple(str(v)[:300] for v in x))
        for x in ll:
            print('   ann L', k, tuple(str(v)[:300] for v in x))


def nrm(v):
    try:
        return json.dumps(json.loads(v), sort_keys=True, ensure_ascii=False)
    except (ValueError, TypeError):
        return v


def short(n):
    d = os.path.join(ROOT, 'out', n)
    g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
    print('#', n, [r['url'] + ' ' + str(r['conclusion']) for r in g['runs']], 'lci exit', l['exit'], (l.get('error') or {}).get('code') if isinstance(l.get('error'), dict) else l.get('error'), 'gaps', l.get('gaps'))
    for k in sorted(set(g['jobs']) | set(l['jobs'])):
        a, b, o = g['jobs'].get(k), l['jobs'].get(k), []
        if not a or not b:
            print('  only', 'lci' if b else 'GitHub', k)
            continue
        if a['conclusion'] != b['conclusion']:
            o.append(f"conclusion G={a['conclusion']} L={b['conclusion']} {b.get('reason')} {b.get('error')}")
        gs = [s for s in a['steps'] if s[0] not in ('Set up job', 'Complete job') and not s[0].startswith('Post Run actions/')]
        ls = [s for s in b['steps'] if not s[0].startswith('Post Run actions/')]
        if [s[1] for s in gs] != [s[1] for s in ls]:
            o.append(f'steps\n      G={gs}\n      L={ls}')
        elif [s[0] for s in gs] != [s[0] for s in ls]:
            o.append(f'names {[(x[0], y[0]) for x, y in zip(gs, ls) if x[0] != y[0]]}')
        for m in sorted(set(a['markers']) | set(b['markers'])):
            x, y = a['markers'].get(m), b['markers'].get(m)
            if nrm(x) != nrm(y):
                o.append(f'{m}: G={x!r} L={y!r}'[:700])
        print('  ', k, a['conclusion'], len(a['markers']), 'markers', 'MATCH' if not o else '')
        for x in o:
            print('     -', x)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'logs':
        for n in names:
            logs(n)
        sys.exit()
    if cmd == 'short':
        for n in names:
            short(n)
            ann(n)
        sys.exit()
    if cmd == 'run':
        subprocess.run(H + ['publish'] + names, check=True)
    for n in names if cmd != 'gh' else []:
        subprocess.run(H + ['linux', n], check=True)
    if cmd in ('run', 'gh'):
        subprocess.run(H + ['gh'] + names, check=True)
    for n in names:
        subprocess.run(H + ['compare', n], stdout=subprocess.DEVNULL)
        short(n)
        ann(n)
