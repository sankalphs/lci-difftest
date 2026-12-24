#!/usr/bin/env python3
"""mw_cmp.py <fixture> [mode] [job-substring]  compares WHY each job is red: steps, last output lines, annotations. Reads $MW/gh and $MW/res."""
import json, os, re, sys, collections
MW = os.environ['MW']
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?'); ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
SKIP = re.compile(r'^(Set up job|Complete job|Post .*|Set up runner|Initialize containers|Stop containers)$')


NOISE = re.compile(r"Node.js 20 is deprecated|DeprecationWarning|Use `node --trace-deprecation|^\[command\]|^\s+at .*(node:|/)|A complete log of this run|^actions/setup-|cache is not restored|^Node\.js v")


def norm(s, work=''):
    s = ANSI.sub('', s.rstrip('\r'))
    if work: s = s.replace(work, '<W>')
    s = re.sub(r'/home/runner/work/lci-difftest/lci-difftest|/__w/lci-difftest/lci-difftest', '<W>', s)
    s = re.sub(r'(/home/runner/work/_temp|/__w/_temp|\S*lci-slots/[^\s:\'"]*?/_temp|\S*/t/lci-[^\s:\'"/]*)', '<T>', s)
    s = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '<U>', s)
    s = re.sub(r'\b[0-9a-f]{12,40}\b', '<H>', s)
    s = re.sub(r'\d+(\.\d+)?\s?(ms|s|seconds)\b', '<t>', s)
    s = re.sub(r'(<T>|\S*/t/lci-temp-0)/_lci/python/venv-\w+|/opt/hostedtoolcache/Python/[\d.]+/x64', '<PY>', s)
    return s.strip()


def ghlines(job): return [TS.sub('', x) for x in job['log'].split('\n')]


def ghtail(lines, n=15):
    """[lines before each '##[error]' that ends a step]"""
    out, cur = [], []
    for x in lines:
        if x.startswith('##[endgroup]') or x.startswith('##[group]'): cur = []; continue
        if x.startswith('##[error]'):
            out += cur[-n:] + [x]; cur = []; continue
        cur.append(x)
    return out


def main(fx, mode='default', sub=''):
    G = json.load(open(f'{MW}/gh/{fx}.json')); R = f'{MW}/res/{fx}-{mode}'; meta = json.load(open(R + '/meta.json')); W = meta['work']
    D = json.load(open(R + '/run/result.json')); L = {}
    anns = collections.defaultdict(list)
    for a in D.get('annotations') or []: anns[(a['job'], a['leg'])].append(a)
    for j in D['jobs']:
        wf = j['key'].split('/')[0]
        for l in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j['status'], 'reason': j['reason'], 'steps': [], 'index': 0, 'error': j.get('error')}]:
            k = wf + '/' + l['name']
            while k in L: k += '#'
            L[k] = (j, l)
    n = same = 0
    for k, g in sorted(G['jobs'].items()):
        if sub and sub not in k: continue
        if k not in L:
            print('==', k, 'ONLY ON GITHUB', g['c']); continue
        j, l = L.pop(k)
        lc = {'failure': 'failure'}.get(l['status'], l['status'])
        if g['c'] != lc and not (g['c'] == 'failure' or lc == 'failure'): 
            if g['c'] != lc: print('==', k, 'CONCLUSION', g['c'], lc, l.get('reason'))
        if g['c'] != 'failure' and lc != 'failure': continue
        n += 1; d = []
        if g['c'] != lc:
            print('==', k, 'CONCLUSION', g['c'], lc, l.get('reason')); continue
        gs = [(a, b, c) for a, b, c in g['steps'] if not SKIP.match(b)]
        ls = [(s['number'], s['name'], s['conclusion'] or s['status']) for s in l.get('steps') or [] if not s['name'].startswith('Post ')]
        if [x[2] for x in gs] != [x[2] for x in ls]: d.append(f'steps: GH {gs}\n       lci {ls}')
        elif [x[1] for x in gs] != [x[1] for x in ls]: d.append(f'step names: GH {[x[1] for x in gs]}\n       lci {[x[1] for x in ls]}')
        lt = []; full = []
        for s in l.get('steps') or []:
            p = f"{R}/run/{s['log']}" if s.get('log') else ''
            t = open(p, errors='replace').read().split('\n') if p and os.path.isfile(p) else []
            full += t
            if s['outcome'] == 'failure':
                lt += [x for x in t if x.strip()][-15:]
                if s.get('error'): lt += s['error'].split('\n')
        if l.get('error'): lt += l['error'].split('\n')
        gl = ghlines(g); gn = {re.sub(r'^##\[\w+\]', '', norm(x)) for x in gl}
        ln = {re.sub(r'^##\[\w+\]', '', norm(x, W)) for x in full + lt} | {norm(x, W) for a in anns[(j['key'], l['index'])] for x in a['message'].split('\n')}
        ml = [x for x in lt if re.sub(r'^##\[\w+\]', '', norm(x, W)) not in gn and x.strip() and not NOISE.search(x)]
        mg = [x for x in ghtail(gl) if re.sub(r'^##\[\w+\]', '', norm(x)) not in ln and x.strip() and not NOISE.search(x)]
        if ml: d.append('only lci: ' + '\n            '.join(x[:260] for x in ml))
        if mg: d.append('only GH:  ' + '\n            '.join(x[:260] for x in mg))
        f = lambda a: (a[0], norm(a[1], W)[:300], a[2], a[3], a[4])
        ga = collections.Counter(f((a['annotation_level'].replace('failure', 'error'), a['message'], a['title'] or '', a['path'] if a['path'] != '.github' else '', a['start_line'] if a['path'] != '.github' else 0)) for a in g['ann'] if not NOISE.search(a['message']))
        la = collections.Counter(f((a['level'], a['message'], a.get('title') or '', a.get('file') or '', a.get('line') or 0)) for a in anns[(j['key'], l['index'])])
        for x, c in (ga - la).items(): d.append(f'ann GH  x{c}: {x}')
        for x, c in (la - ga).items(): d.append(f'ann lci x{c}: {x}')
        fl = [x for x in D['failures'] if x['job'] == j['key'] and x['leg'] == l['index']]
        pass
        if d:
            print('==', k); [print('  ', x) for x in d]
            for x in fl: print('   fail:', x['step'], x['code'], '|', x['error'][:200], '| fix:', x['fix'][:200], '| hint:', x['hint'])
        else: same += 1
    for k, (j, l) in L.items():
        if not sub: print('==', k, 'ONLY IN LCI', l['status'], l.get('reason'))
    print(f'{fx} {mode}: red compared {n}, same {same}')


if __name__ == '__main__': main(*sys.argv[1:])
