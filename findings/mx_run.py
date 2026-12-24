#!/usr/bin/env python3
"""MX: run the workflows of mx_gen.py with --parallel 1, 2, 4 in three modes and compare.

MX=<work folder> LCI=<absolute path of lci> mx_run.py <first seed> <last seed> [mode,...] [parallel,...]
Each run gets the HOME and TMPDIR of the caller. Prints one line for each difference to
--parallel 1 of the same mode and to the default mode.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mx_gen

MX, LCI = os.environ['MX'], os.environ.get('LCI', 'lci')
MODES = {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}


def norm(t, run):
    t = t.replace(run, '<run>')
    t = re.sub(re.escape(MX) + r'[^\s"\',:)]*', '<path>', t)
    t = t.replace('checkout: reused the workspace of the last run of this leg; only changed files are written\n', '')
    t = re.sub(r'^err (\S+)\nout (\S+)$', r'out \2\nerr \1', t, flags=re.M)  # stdout and stderr are two pipes
    t = re.sub(r'\b\d{12,20}\b', '<id>', t)
    t = re.sub(r'\d{4}-\d\d-\d\dT[\d:.]+Z', '<time>', t)
    return re.sub(r'\b\d+(\.\d+)?(ms|s)\b', '<dur>', t)


def view(repo, args):
    p = subprocess.run([LCI, 'run', '--json', '--no-cache'] + args, cwd=repo, capture_output=True, text=True, timeout=300)
    e = json.loads(p.stdout)
    r = e.get('result') or {}
    d = r.get('log_dir')
    if not d:
        return {'error': json.dumps(e.get('error'))}
    f = json.load(open(os.path.join(d, 'result.json')))
    run = r['run_id']
    v = {'exit': p.returncode, 'ok': e['ok'], 'summary': {k: x for k, x in f.get('summary', {}).items()}}
    for j in f['jobs']:
        v['job ' + j['key']] = [j['status'], j.get('reason'), norm(json.dumps(j.get('outputs'), sort_keys=True), run)]
        for l in j.get('legs') or []:
            k = f'leg {j["key"]} {l["name"]}'
            v[k] = [l['status'], l.get('reason'), norm(l.get('error') or '', run), norm(json.dumps(l.get('outputs'), sort_keys=True), run)]
            for s in l.get('steps') or []:
                q = os.path.join(d, s.get('log') or '-')
                t = open(q, errors='replace').read() if os.path.isfile(q) else ''
                v[f'{k} step {s["number"]}'] = [s['name'], s.get('status'), s.get('outcome'), s.get('conclusion'), s.get('reason'), s.get('exit_code'),
                                                 norm(json.dumps(s.get('outputs'), sort_keys=True), run), norm(t, run)]
    for k in ('annotations', 'shimmed', 'skipped', 'gaps', 'warnings', 'failures', 'missing_secrets'):
        v[k] = [norm(json.dumps({a: b for a, b in x.items() if a not in ('seconds',)} if isinstance(x, dict) else x, sort_keys=True), run)
                for x in (f.get(k) or r.get(k) or [])]
    v['steps summary'] = []
    for root, _, fs in os.walk(d):
        for n in sorted(fs):
            if 'summary' in n:
                v['steps summary'].append(n + norm(open(os.path.join(root, n), errors='replace').read(), run))
    v['steps summary'].sort()
    return v


def diff(a, b, tag):
    n = 0
    for k in list(a) + [k for k in b if k not in a]:
        if a.get(k) != b.get(k):
            n += 1
            if n <= 6:
                x, y = a.get(k), b.get(k)
                if isinstance(x, list) and isinstance(y, list):
                    same = sorted(map(str, x)) == sorted(map(str, y))
                    i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                    x, y = (x[i:i+1], y[i:i+1])
                    k += ' (order only)' if same else ''
                print(f'  {tag}: {k}\n     {str(x)[:300]}\n     {str(y)[:300]}', flush=True)
    if n > 6:
        print(f'  {tag}: {n - 6} more; the views are in MX/fuzz')
    return n


if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2])
    modes = sys.argv[3].split(',') if len(sys.argv) > 3 else list(MODES)
    pars = sys.argv[4].split(',') if len(sys.argv) > 4 else ['1', '2', '4']
    runs = bad = 0
    for seed in range(a, b + 1):
        repo = os.path.join(MX, 'fuzz', f's{seed}')
        if not os.path.exists(repo):
            for p, t in mx_gen.gen(seed, os.environ.get('MX_SETUP', '1') == '1').items():
                q = os.path.join(repo, p)
                os.makedirs(os.path.dirname(q), exist_ok=True)
                open(q, 'w').write(t)
            for c in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-qm', 'x'], ['remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git']):
                subprocess.run(['git'] + c, cwd=repo, check=True)
        base = None
        for m in modes:
            one = None
            for p in pars:
                # each run starts from the same tree and the same home files
                subprocess.run(['git', 'clean', '-fdxq'], cwd=repo, check=True)
                v = view(repo, MODES[m] + ['--parallel', p])
                runs += 1
                json.dump(v, open(os.path.join(MX, 'fuzz', f's{seed}-{m}-{p}.json'), 'w'), indent=1)
                if one is None:
                    one = v
                    if base is None:
                        base = v
                    else:
                        bad += diff({k: x for k, x in base.items() if k[:3] in ('job', 'leg') and ' step ' not in k}, {k: x for k, x in v.items() if k[:3] in ('job', 'leg') and ' step ' not in k}, f's{seed} {modes[0]}/{m}') > 0
                else:
                    bad += diff(one, v, f's{seed} {m} p{pars[0]}/p{p}') > 0
        print(f's{seed} done: {len(base)} values, exit {base.get("exit")} {base.get("error", "")[:200]}', flush=True)
    print('runs', runs, 'pairs with a difference', bad)
