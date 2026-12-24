#!/usr/bin/env python3
"""Run fixtures with lci as root and as a normal user, two runs one after the other, and compare each with GitHub.

  LD_WORK=<folder that the normal user can reach> python3 findings/ld_run.py [-u user,root] [-m default,isolate,hosted] [-n 2] [-b e0] <fixture>...

$LD_WORK holds bin/e0/lci, bin/5b/lci and userenv.sh (runs a command as uid 61999, or with -root as root, with a clean env).
Each fixture x user x mode has its own clone, HOME and TMPDIR; the tool cache is one per user. Needs out/<fixture>/gh.json.
"""
import argparse, json, os, re, signal, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'harness'))
import difftest as D  # noqa: E402
from local import norm_status, markers_from  # noqa: E402
B = os.environ['LD_WORK']
URL = 'https://github.com/sankalphs/lci-difftest.git'


def as_user(user, args, cwd, env=None, timeout=300):
    p = subprocess.Popen([B + '/userenv.sh'] + (['-root'] if user == 'root' else []) + args, cwd=cwd, env={**os.environ, **(env or {})},
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace', start_new_session=True)
    try:
        o, e = p.communicate(timeout=timeout)
        return p.returncode, o, e
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)  # only the group that this script started
        o, e = p.communicate()
        return 'timeout', o, e


def parse(o, e):
    try:
        env = json.loads(o)
    except Exception:
        return {'error': 'bad json: ' + (o[-500:] + e[-500:])}, {}
    r = env.get('result') or {}
    ld = r.get('log_dir') or ''
    full = r
    if os.path.exists(os.path.join(ld, 'result.json')):
        full = json.load(open(os.path.join(ld, 'result.json')))
    jobs = {}
    for j in full.get('jobs', []):
        wf = j['key'].split('/')[0]
        for leg in j.get('legs') or [None]:
            if leg is None:
                jobs[wf + '/' + (j.get('name') or j['id'])] = {'conclusion': norm_status(j.get('status')), 'steps': [], 'markers': {}, 'exit_codes': [], 'err': j.get('reason', '')}
                continue
            steps, marks, codes, errs = [], {}, [], []
            for st in leg.get('steps') or []:
                c = norm_status(st.get('conclusion') or st.get('status'))
                steps.append([st.get('name'), c])
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                    codes.append(st['exit_code'])
                p = os.path.join(ld, st.get('log') or '')
                if st.get('log') and os.path.isfile(p):
                    t = open(p, errors='replace').read()
                    marks.update(markers_from(t))
                    if c == 'failure':
                        errs.append((st.get('name') or '')[:50] + ' :: ' + ' | '.join(t.strip().splitlines()[-3:])[-500:])
            jobs[wf + '/' + leg.get('name', j['id'])] = {'conclusion': norm_status(leg.get('status')), 'steps': steps, 'markers': marks, 'exit_codes': codes,
                                                        'err': ' || '.join(errs) or leg.get('error', '') or leg.get('reason', '')}
    return env, jobs


def compare(name, lj):
    g = json.load(open(os.path.join(D.out_dir(name), 'gh.json')))
    ign = [re.compile(x) for x in D.GLOBAL_IGNORE + D.cfg(name).get('ignore_markers', [])]
    gj = {k: v for k, v in g['jobs'].items() if v['os'] == 'linux'}
    d = []
    for k in sorted(set(gj) | set(lj)):
        a, b = gj.get(k), lj.get(k)
        if a is None or b is None:
            d.append(f'{k}: only on ' + ('GitHub' if b is None else 'lci'))
            continue
        if a['conclusion'] != b['conclusion']:
            d.append(f"{k}: GitHub={a['conclusion']} lci={b['conclusion']} [{b['err'][:420]}]")
        x, y = [[s[1] for s in j['steps'] if not D.SKIP_GH_STEPS.match(s[0] or '')] for j in (a, b)]
        if x != y and a['conclusion'] == b['conclusion']:
            d.append(f'{k}: steps GitHub={x} lci={y} [{b["err"][:300]}]')
        for m in sorted(set(a['markers']) | set(b['markers'])):
            if not any(i.search(m) for i in ign) and a['markers'].get(m) != b['markers'].get(m):
                d.append(f"{k} {m}: GitHub={a['markers'].get(m)!r} lci={b['markers'].get(m)!r}"[:260])
    return d


def clone(user, name, w):
    os.makedirs(w)
    for s in ('home', 'tmp'):
        os.makedirs(w + '/' + s)
        if user != 'root':
            os.chown(w + '/' + s, 61999, 61999)
    if user != 'root':
        os.chown(w, 61999, 61999)
    e = {'LD_HOME': w + '/home', 'LD_TMP': w + '/tmp'}
    br = 'fx/' + name
    sh = f'''set -e; git config --global user.name difftest; git config --global user.email difftest@example.invalid
git clone -q --single-branch -b {br} {URL} r; cd r; git branch --unset-upstream; git update-ref -d refs/remotes/origin/{br}'''
    c, o, x = as_user(user, ['bash', '-c', sh], w, e)
    if c:
        sys.exit(f'clone {name}: {x}')
    return e


def main():
    a = argparse.ArgumentParser()
    a.add_argument('-u', default='user,root'); a.add_argument('-m', default='default,isolate,hosted'); a.add_argument('-n', type=int, default=2)
    a.add_argument('-b', default='e0'); a.add_argument('-t', default='a'); a.add_argument('-o'); a.add_argument('names', nargs='+')
    a = a.parse_args()
    for name in a.names:
        for user in a.u.split(','):
            for mode in a.m.split(','):
                w = f"{B}/{'r' if user == 'root' else 'u'}/w/{name}-{mode}-{a.b}{a.t}"
                e = clone(user, name, w)
                for i in range(a.n):
                    args = [f'{B}/bin/{a.b}/lci', 'run', '--json', '--os-policy', 'strict', '--no-cache'] + ([] if mode == 'default' else ['--' + mode]) + D.cfg(name).get('lci_args', [])
                    c, o, x = as_user(user, args, w + '/r', {**e, 'LD_ENV': f"LCI_DOCKER=0 GOCACHE={B}/{'r' if user == 'root' else 'u'}/gocache"})
                    env, jobs = parse(o, x)
                    err = env.get('error')
                    if isinstance(err, dict) and err.get('code') == 'run.job_failed':
                        err = None
                    d = compare(name, jobs) + ([f'lci error: {json.dumps(err)[:500]}'] if err else [])
                    rec = {'fixture': name, 'user': user, 'mode': mode, 'run': i + 1, 'bin': a.b, 'exit': c, 'diffs': d,
                           'warnings': (env.get('warnings') or (env.get('result') or {}).get('warnings') or [])}
                    if a.o:
                        open(a.o, 'a').write(json.dumps(rec) + '\n')
                    print(f'{name} {user} {mode} {i + 1} exit={c}', 'MATCH' if not d else '\n   ' + '\n   '.join(d), flush=True)


main()
