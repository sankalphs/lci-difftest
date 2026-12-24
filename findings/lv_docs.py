#!/usr/bin/env python3
"""LV: every YAML block of the GitHub Actions docs as a workflow or action file.

lv_docs.py <docs checkout> <out dir>    writes blocks.json (file, line, hash, kind, text), pages/<page>.md (rendered as fpt)
The docs are data: liquid tags are filled in, `ifversion` is read as fpt (GitHub.com Free).
"""
import bisect, glob, hashlib, json, os, re, sys, textwrap
import yaml
DOCS, OUT = (sys.argv + ['', ''])[1:3]
TRUE = {'fpt', 'actions-nga', 'artifact-attestations', 'artifacts-v3-deprecation', 'actions-hosted-runners', 'actions-cache-mode', 'actions-workflow-lockfiles', 'actions-artifacts-file',
        'actions-environments-without-deployments', 'vulnerability-alerts-permission', 'actions-paths-filter-limit', 'code-quality', 'copilot', 'dependabot-oidc-support', 'issue-fields', 'immutable-releases',
        'artifact-metadata', 'actions-ref-protected-ruleset', 'actions-windows-arm', 'packages-npm-v2', 'virtual-registry', 'default-pull-req-target-policy', 'repository-actions-runners', 'actions-sbom', 'actions-OIDC-check-run-id-claim'}
TAG = re.compile(r'\{%-?\s*(.*?)\s*-?%\}|\{\{-?\s*(site|page|currentVersion|allVersions)[^}]*\}\}', re.S)


def cond(c):
    def one(t):
        t = t.strip()
        if t.startswith('not '): return not one(t[4:])
        return t.split()[0] in TRUE and len(t.split()) == 1
    return any(all(one(y) for y in x.split(' and ')) for x in c.split(' or '))


VARS = {}


def var(path):
    f, *rest = path.split('.')
    if f not in VARS:
        p = f'{DOCS}/data/variables/{f}.yml'; VARS[f] = yaml.safe_load(open(p)) if os.path.exists(p) else {}
    v = VARS[f]
    for k in rest: v = v.get(k) if isinstance(v, dict) else None
    return str(v) if v is not None else f'MISSING({path})'


def render(path, depth=0, raw_=False):
    """[(text, file, line)]"""
    t = open(path, encoding='utf-8').read(); rel = os.path.relpath(path, DOCS); out = []; pos = 0; st = [(True, True)]; raw = False; line = 1; com = False
    def emit(x, ln):
        if all(s[0] for s in st) and not com and x: out.append((x, rel, ln))
    for m in TAG.finditer(t):
        a = m.group(1)
        ln = 1 + t.count('\n', 0, pos); chunk = t[pos:m.start()]; emit(chunk, ln); pos = m.end(); here = 1 + t.count('\n', 0, m.start())
        if a is None: emit(m.group(0) if raw else 'SITE', here); continue
        if raw:
            if a == 'endraw': raw = False
            else: emit(m.group(0), here)
            continue
        w = a.split()[0] if a.split() else ''
        if w == 'raw': raw = True
        elif w in ('ifversion', 'if', 'unless'): v = cond(a[len(w):].strip()); st.append((v, v))
        elif w == 'elsif': b = st.pop(); v = not b[1] and cond(a[5:].strip()); st.append((v, b[1] or v))
        elif w == 'else': b = st.pop(); st.append((not b[1], True))
        elif w in ('endif', 'endunless'): st.pop()
        elif w == 'comment': com = True
        elif w == 'endcomment': com = False
        elif w in ('data', 'indented_data_reference') and depth < 6:
            r = a.split()[1]; k, _, rest = r.partition('.')
            if k == 'variables': x = [(var(rest), rel, here)]
            else:
                p = f'{DOCS}/data/reusables/' + rest.replace('.', '/') + '.md'; x = render(p, depth + 1) if os.path.exists(p) else [(f'MISSING({r})', rel, here)]
                if x: x[-1] = (x[-1][0].rstrip('\n'),) + x[-1][1:]
                sp = re.search(r'spaces=(\d+)', a); pre = re.search(r'[^\n]*$', t[:m.start()]).group(0)
                ind = ' ' * int(sp.group(1)) if sp else (pre if pre.strip() == '' else '')
                if ind: x = [(c.replace('\n', '\n' + ind), f, l) for c, f, l in x]
            if all(s[0] for s in st) and not com: out += x
        # octicon, bash, linux, webui, rowheaders, note ...: nothing
    emit(t[pos:], 1 + t.count('\n', 0, pos))
    return out


def flat(seg):
    s = ''.join(x[0] for x in seg); off = []; n = 0
    for x in seg: off.append(n); n += len(x[0])
    def where(p):
        i = bisect.bisect_right(off, p) - 1; x = seg[i]; return x[1], x[2] + x[0].count('\n', 0, p - off[i])
    return s, where


WF = {'on', 'env', 'defaults', 'permissions', 'concurrency', 'run-name', 'name', 'jobs', 'cache-mode'}
JOB = {'runs-on', 'strategy', 'steps', 'container', 'services', 'environment', 'needs', 'outputs', 'timeout-minutes', 'if', 'uses', 'with', 'secrets', 'continue-on-error', 'concurrency', 'permissions', 'env', 'defaults', 'name', 'snapshot', 'cache-mode', 'cancel-timeout-minutes'}
STEP = {'id', 'if', 'name', 'uses', 'run', 'shell', 'with', 'env', 'continue-on-error', 'timeout-minutes', 'working-directory', 'background', 'wait', 'wait-all', 'cancel', 'parallel'}
ind = textwrap.indent
RUN = 'runs-on: ubuntu-latest\n'


def cls(text):
    """(kind, whole file)"""
    t = re.sub(r'^\s*(\.\.\.|…)\s*$\n?', '', text, flags=re.M)
    try: d = yaml.load(t, yaml.BaseLoader)
    except yaml.YAMLError as e:
        return ('broken' if re.search(r'^\s*jobs:', t, re.M) else 'unparsed'), t
    if isinstance(d, list):
        if d and all(isinstance(x, dict) and set(x) <= STEP and set(x) & {'uses', 'run', 'wait', 'wait-all', 'cancel', 'parallel', 'name'} for x in d): return 'steps', 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n' + ind(textwrap.dedent(t), '      ')
        return 'other', t
    if not isinstance(d, dict): return 'other', t
    k = set(d); t = textwrap.dedent(t)
    if 'jobs' in k: return ('workflow', t) if 'on' in k else ('workflow-no-on', 'on: push\n' + t)
    if 'runs' in k: return 'action', t if 'name' in k else 'name: x\ndescription: x\n' + t
    if k <= {'name', 'description', 'author', 'inputs', 'outputs', 'branding'} and k & {'inputs', 'outputs', 'branding'}: 
        o = d.get('outputs'); comp = isinstance(o, dict) and any(isinstance(x, dict) and 'value' in x for x in o.values())
        return 'action-part', ('name: x\ndescription: x\n' if 'name' not in k else '') + t.rstrip('\n') + '\nruns:\n  using: composite\n  steps:\n    - run: echo x\n      shell: bash\n'
    if 'on' in k and k <= WF: return 'trigger', t.rstrip('\n') + '\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n'
    if 'steps' in k and k <= JOB or 'runs-on' in k and k <= JOB or k & {'strategy', 'container', 'services', 'environment', 'snapshot'} and k <= JOB:
        add = ('' if 'runs-on' in k else RUN) + ('' if 'steps' in k else 'steps:\n  - run: echo hi\n')
        return 'job', 'on: push\njobs:\n  j:\n' + ind(add + t, '    ')
    if k <= WF: return 'top', 'on: push\n' + t.rstrip('\n') + '\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n'
    if k <= STEP: return 'step', 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      -\n' + ind(t, '        ')
    if k <= JOB: return 'job', 'on: push\njobs:\n  j:\n' + ind(RUN + 'steps:\n  - run: echo hi\n' + t, '    ')
    if all(isinstance(v, dict) and set(v) & {'runs-on', 'steps', 'uses'} and set(v) <= JOB for v in d.values()): return 'jobs', 'on: push\njobs:\n' + ind(t, '  ')
    return 'other', t


def main():
    os.makedirs(OUT + '/pages', exist_ok=True); B = {}
    files = sorted(glob.glob(DOCS + '/content/actions/**/*.md', recursive=True)) + sorted(glob.glob(DOCS + '/data/reusables/actions/**/*.md', recursive=True))
    for f in files:
        s, where = flat(render(f)); rel = os.path.relpath(f, DOCS)
        if rel.startswith('content'): open(OUT + '/pages/' + rel[16:].replace('/', '__'), 'w').write(s)
        for m in re.finditer(r'^([ \t]*)(`{3,}) *(\w*)([^\n]*)\n(.*?)^[ \t]*\2[ \t]*$', s, re.M | re.S):
            if m.group(3).lower() not in ('yaml', 'yml'): continue
            body = m.group(5); src, line = where(m.start(5)); i = m.group(1)
            body = '\n'.join(l[len(i):] if l.startswith(i) else l.lstrip() if not l.strip() else l for l in body.split('\n'))
            h = hashlib.sha1(body.strip().encode()).hexdigest()[:10]
            if h in B:
                if rel not in B[h]['pages']: B[h]['pages'].append(rel)
                continue
            kind, text = cls(body); B[h] = dict(hash=h, file=src, line=line, pages=[rel], kind=kind, body=body, text=text)
    L = sorted(B.values(), key=lambda b: (b['file'], b['line'])); json.dump(L, open(OUT + '/blocks.json', 'w'), indent=1)
    import collections; print(len(L), collections.Counter(b['kind'] for b in L)); print('MISSING in', sum('MISSING(' in b['text'] for b in L))


if __name__ == '__main__': main()
