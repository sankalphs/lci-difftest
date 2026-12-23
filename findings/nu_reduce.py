"""NU: automatic reducer. Removes jobs, steps and keys of the workflows of a fixture while lci still prints the wrong value.
   nu_reduce.py <fixture> <file.yml> <job,job,...> <regex that the DIFF:: lines must match> [stub]
stub: first replace the steps of every job that is not in the job list by `exit 1` / `true` of the same result is not done; only removal.
Result: $NUS/red/<fixture>-final. The caller checks it on GitHub."""
import copy, glob, json, os, re, shutil, subprocess, sys, time
import yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nu_gen as G
S = os.environ['NUS']
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, file, jobs, rx = sys.argv[1:5]
src = f'{R}/fixtures/{fx}'
W = f'{S}/red/{fx}-{int(time.time())}'
n = 0


class Y(yaml.SafeLoader):
    """YAML 1.2 booleans: `on` stays a string"""


Y.yaml_implicit_resolvers = {k: [q for q in v if q[0] != 'tag:yaml.org,2002:bool'] for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Y.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile('^(true|false|True|False)$'), list('tTfF'))


def load(p):
    d = yaml.load(open(p), Loader=Y)
    return json.loads(json.dumps(d))


def reach(wf, f, seen):
    if f in seen or f not in wf:
        return seen
    seen.add(f)
    for j in (wf[f].get('jobs') or {}).values():
        u = j.get('uses', '') if isinstance(j, dict) else ''
        if u.startswith('./.github/workflows/'):
            reach(wf, u.split('/')[-1], seen)
    return seen


def test(wf):
    global n
    n += 1
    d = f'{W}/t{n}'
    os.makedirs(d)
    shutil.copytree(src + '/.github', d + '/.github', symlinks=True)
    for p in glob.glob(d + '/.github/workflows/*'):
        os.unlink(p)
    for f in reach(wf, file, set()):
        yaml.safe_dump(wf[f], open(f'{d}/.github/workflows/{f}', 'w'), sort_keys=False, allow_unicode=True)
    env = {'PATH': os.environ['PATH'], 'HOME': S + '/home', 'TMPDIR': S + '/tmp'}
    for a in (['init', '-q', '-b', 'fx/' + fx], ['remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], ['add', '-A'],
              ['-c', 'user.name=d', '-c', 'user.email=d@example.invalid', 'commit', '-qm', 'x']):
        subprocess.run(['git', *a], cwd=d, env=env, check=True)
    p = subprocess.run(['lci', 'run', '--json', '--no-cache', '--parallel', '4'], cwd=d, env=env, capture_output=True, text=True, timeout=170)
    try:
        ld = json.loads(p.stdout)['result']['log_dir']
    except Exception:
        print(n, 'no result', p.stdout[:200])
        return False
    t = '\n'.join(l for q in glob.glob(ld + '/**/*.log', recursive=True) for l in open(q, errors='replace') if 'DIFF::' in l and '$(' not in l)
    ok = bool(re.search(rx, t))
    print(n, ok, sum(len(json.dumps(v)) for f, v in wf.items() if f in reach(wf, file, set())), flush=True)
    return ok


def cands(wf):
    """(description, function on a copy) from large to small"""
    for f in sorted(reach(wf, file, set())):
        js = wf[f].get('jobs') or {}
        for j in list(js):
            yield f'{f} job {j}', lambda w, f=f, j=j: drop(w[f], j)
    for f in sorted(reach(wf, file, set())):
        for j, v in (wf[f].get('jobs') or {}).items():
            st = v.get('steps') or []
            if len(st) > 1:
                h = len(st) // 2
                yield f'{f} {j} steps first half', lambda w, f=f, j=j, h=h: w[f]['jobs'][j].update(steps=w[f]['jobs'][j]['steps'][h:])
                yield f'{f} {j} steps second half', lambda w, f=f, j=j, h=h: w[f]['jobs'][j].update(steps=w[f]['jobs'][j]['steps'][:h])
                for i in range(len(st)):
                    yield f'{f} {j} step {i}', lambda w, f=f, j=j, i=i: w[f]['jobs'][j]['steps'].pop(i)
            for k in list(v):
                if k not in ('steps', 'uses', 'runs-on'):
                    yield f'{f} {j} key {k}', lambda w, f=f, j=j, k=k: w[f]['jobs'][j].pop(k)
        o = wf[f].get('on')
        c = (o or {}).get('workflow_call') if isinstance(o, dict) else None
        for part in ('outputs', 'inputs', 'secrets'):
            for k in list((c or {}).get(part) or {}):
                yield f'{f} {part} {k}', lambda w, f=f, part=part, k=k: w[f]['on']['workflow_call'][part].pop(k)
        for k in list(wf[f]):
            if k not in ('on', 'jobs', 'name'):
                yield f'{f} top {k}', lambda w, f=f, k=k: w[f].pop(k)


def drop(w, j):
    del w['jobs'][j]
    for v in w['jobs'].values():
        nd = v.get('needs')
        if nd:
            nd = [x for x in ([nd] if isinstance(nd, str) else nd) if x != j]
            v['needs'] = nd
            if not nd:
                del v['needs']


wf = {os.path.basename(p): load(p) for p in glob.glob(src + '/.github/workflows/*.yml')}
keep = jobs.split(',')
for j in list(wf[file]['jobs']):
    if j not in keep:
        drop(wf[file], j)
end = time.time() + float(os.environ.get('LIMIT', '600'))
assert test(wf), 'the start does not show the difference'
changed = True
while changed and time.time() < end:
    changed = False
    for what, fn in list(cands(wf)):
        if time.time() > end:
            break
        c = copy.deepcopy(wf)
        try:
            fn(c)
        except (KeyError, IndexError):
            continue
        if any(not v.get('jobs') for f, v in c.items() if f in reach(c, file, set())):
            continue
        if test(c):
            print('  removed', what, flush=True)
            wf, changed = c, True
print('FINAL', f'{W}')
os.makedirs(W + '/final')
for f in reach(wf, file, set()):
    yaml.safe_dump(wf[f], open(f'{W}/final/{f}', 'w'), sort_keys=False, allow_unicode=True)
    print('---', f)
    print(open(f'{W}/final/{f}').read())
