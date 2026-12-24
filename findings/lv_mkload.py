#!/usr/bin/env python3
"""LV: fixtures lv-load1.. from blocks.json: every workflow block as its own file. Nothing in them runs: `on: push` becomes
`on: workflow_dispatch`, a trigger example gets a job with `if: false`. Incomplete examples (no runs-on, a step with only a name) also get
a completed twin (c-<hash>.yml). lv_mkload.py <blocks.json>"""
import json, os, re, shutil, sys
import yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = [b for b in json.load(open(sys.argv[1])) if b['kind'] not in ('other', 'unparsed', 'broken') and not b['kind'].startswith('action')]
STEPBODY = {'uses', 'run', 'wait', 'wait-all', 'cancel', 'parallel'}


def get(m, k):
    for a, b in m.value:
        if a.value == k: return a, b
    return None, None


def nopush(t):
    """no run on a branch push"""
    try: d = yaml.load(t, yaml.BaseLoader)
    except yaml.YAMLError: return t
    on = d.get('on'); evs = [on] if isinstance(on, str) else list(on or [])
    p = on.get('push') if isinstance(on, dict) else None
    hot = 'create' in evs or 'push' in evs and not (isinstance(p, dict) and ('branches' in p or 'tags' in p and 'branches-ignore' not in p))
    if not hot: return t
    n = yaml.compose(t); k, v = get(n, 'on'); a = k.start_mark.index; e = v.end_mark.index
    while e > a and t[e - 1] in ' \n\t': e -= 1
    keep = [x for x in evs if x not in ('push', 'create')]
    if isinstance(on, dict) and keep:  # drop only the push part
        q, w = get(v, 'push' if 'push' in evs else 'create'); s = q.start_mark.index; f = w.end_mark.index if w.value else q.end_mark.index + 1
        while f > s and t[f - 1] in ' \n\t': f -= 1
        return t[:s] + 'watch:' + t[f:] if 'watch' not in evs else t[:s] + 'fork:' + t[f:]
    return t[:a] + 'on: workflow_dispatch' + t[e:]


def complete(t):
    n = yaml.compose(t); L = t.split('\n'); ins = []; k, jobs = get(n, 'jobs')
    if not isinstance(jobs, yaml.MappingNode): return t
    for jk, j in jobs.value:
        if not isinstance(j, yaml.MappingNode) or get(j, 'uses')[0]: continue
        col = j.start_mark.column; ln = j.start_mark.line; end = max(v.end_mark.line for _, v in j.value)
        while end > ln and (end >= len(L) or not L[end].strip() or len(L[end]) - len(L[end].lstrip()) < col): end -= 1
        ro = get(j, 'runs-on')
        if not ro[0]: ins.append((ln, ' ' * col + 'runs-on: ubuntu-latest'))
        s = get(j, 'steps')
        if not s[0]: ins.append((end + 1, ' ' * col + 'steps:\n' + ' ' * col + '  - run: echo hi'))
        elif isinstance(s[1], yaml.SequenceNode):
            for x in s[1].value:
                if isinstance(x, yaml.MappingNode) and not STEPBODY & {a.value for a, _ in x.value}:
                    c = x.start_mark.column; ins.append((x.start_mark.line + 1, ' ' * c + 'run: echo hi'))
        elif not s[1].value: ins.append((s[0].start_mark.line + 1, ' ' * col + '  - run: echo hi'))
    if not ins: return t
    for ln, x in sorted(ins, reverse=True): L.insert(ln, x)
    return '\n'.join(L)


files = {}; idx = {}
for b in B:
    t = b['text']
    if b['kind'] == 'trigger': t = re.sub(r'(\n  j:\n)', r'\1    if: false\n', t)
    else: t = nopush(t)
    files['b-' + b['hash']] = t; idx['b-' + b['hash']] = [b['file'], b['line'], b['kind']]
    try: c = complete(t)
    except yaml.YAMLError: c = t
    if c != t:
        try: yaml.compose(c); files['c-' + b['hash']] = c; idx['c-' + b['hash']] = [b['file'], b['line'], b['kind'] + ' completed']
        except yaml.YAMLError as e: print('bad completion', b['hash'], b['file'], b['line'], str(e)[:80])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 4; ks = sorted(files)
for i in range(n):
    d = f'{ROOT}/fixtures/lv-load{i + 1}/.github/workflows'
    if os.path.isdir(d):
        for f in os.listdir(d): os.remove(f'{d}/{f}')
    os.makedirs(d, exist_ok=True)
    for k in ks[i::n]: open(f'{d}/{k}.yml', 'w').write(files[k])
json.dump(idx, open(ROOT + '/findings/lv_blocks.json', 'w'), indent=0)
print(len(files), sum(k[0] == 'c' for k in files))
