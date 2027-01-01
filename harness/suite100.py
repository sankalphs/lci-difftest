#!/usr/bin/env python3
"""The 100-test suite (fixtures/suite-100): GitHub Actions against two lci binaries.

  suite100.py publish <round>              push the fixture to fx/suite-100 (one commit per round)
  suite100.py gh <round>                   wait for the runs of that commit, write gh-r<round>.json
  suite100.py lci <side> <binary> <round> <mode> [lci args]   run the whole suite once in a clone
  suite100.py each <side> <binary> <round> <mode> [lci args]  run each test alone (time per test)
mode is a label of the output file. Output: out/suite-100/. HOME of each side is private (tool caches are not shared).
Results are compared by suite100_report.py.
"""
import json, os, re, shutil, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D, linux_host as L, local as N  # noqa: E402

NAME = 'suite-100'
FX = os.path.join(D.ROOT, 'fixtures', NAME)
OUT = D.out_dir(NAME)
BASE = os.path.expanduser('~/.cache/lci-difftest/' + NAME)


def dump(name, x):
    json.dump(x, open(os.path.join(OUT, name), 'w'), indent=1)


def load(name):
    return json.load(open(os.path.join(OUT, name)))


def publish(rnd):
    D.publish(NAME)
    m = D.meta(NAME)
    dump(f'meta-r{rnd}.json', m)


def gh(rnd):
    m = load(f'meta-r{rnd}.json')
    runs, t0 = [], time.time()
    while time.time() - t0 < 1500:
        runs, page = [], 1
        while True:
            p = D.api(f'repos/{D.REPO}/actions/runs?head_sha={m["sha"]}&per_page=100&page={page}')['workflow_runs']
            runs += p
            if len(p) < 100:
                break
            page += 1
        if runs and time.time() - m['pushed'] > 90 and all(r['status'] == 'completed' for r in runs):
            break
        time.sleep(15)
    out = {'sha': m['sha'], 'pushed': m['pushed'], 'tests': {}}
    from concurrent.futures import ThreadPoolExecutor

    def one(r):
        jobs = {}
        for j in D.api(f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100')['jobs']:
            log = ''
            if j['conclusion'] not in ('skipped', None) and j['steps']:
                for _ in range(3):
                    try:
                        log = D.sh(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'])
                        break
                    except subprocess.CalledProcessError:
                        time.sleep(2)
            marks, codes = {}, []
            for line in log.splitlines():
                line = D.TS.sub('', line.rstrip('\r'))
                mm, ee = D.MARK.match(line), D.EXIT.search(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                if ee:
                    codes.append(int(ee.group(1)))
            try:
                ann = [[a['annotation_level'], a['message'], a['path'], a['start_line']] for a in
                       D.api(f'repos/{D.REPO}/check-runs/{j["id"]}/annotations?per_page=100')]
            except subprocess.CalledProcessError:
                ann = None
            jobs[j['name']] = {'conclusion': j['conclusion'], 'created': j['created_at'], 'started': j['started_at'],
                               'completed': j['completed_at'], 'markers': marks, 'exit_codes': codes, 'annotations': ann,
                               'steps': [[s['name'], s['conclusion'], s['started_at'], s['completed_at']] for s in j['steps']]}
        return os.path.basename(r['path']), {'id': r['id'], 'url': r['html_url'], 'conclusion': r['conclusion'],
                                             'created': r['created_at'], 'updated': r['updated_at'], 'jobs': jobs}
    with ThreadPoolExecutor(6) as ex:
        out['tests'] = dict(ex.map(one, runs))
    dump(f'gh-r{rnd}.json', out)
    print('gh round', rnd, len(out['tests']), 'runs')


def measure(cmd, cwd, env):
    """Wall time, CPU of the process and all its children, and the peak memory of the process itself (VmHWM)."""
    t0, c0 = time.perf_counter(), os.times()
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    peak = [0]

    def watch():
        while p.returncode is None:
            try:
                for ln in open(f'/proc/{p.pid}/status'):
                    if ln.startswith('VmHWM'):
                        peak[0] = max(peak[0], int(ln.split()[1]))
            except OSError:
                return
            time.sleep(0.02)
    th = threading.Thread(target=watch, daemon=True)
    th.start()
    so, se = p.communicate()
    c1 = os.times()
    return {'wall': round(time.perf_counter() - t0, 3), 'exit': p.returncode, 'rss_kib': peak[0],
            'cpu': round(c1.children_user - c0.children_user + c1.children_system - c0.children_system, 3)}, \
        so.decode('utf-8', 'replace'), se.decode('utf-8', 'replace')


def clone(side, rnd):
    m = load(f'meta-r{rnd}.json')
    work = os.path.join(BASE, side, 'work')
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.dirname(work), exist_ok=True)
    br = m['branch']
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--no-tags', '--branch', br, D.URL, work], check=True)
    subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], check=True)
    subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + br], check=True)
    os.environ['DT_HOME'] = os.path.join(BASE, side, 'home')
    env = L.clean_env()
    env.pop('NODE_OPTIONS', None)  # of the sandbox, not of a user; lci passes the host env to steps
    return work, env


def jobs_of(text):
    res = {'error': None, 'tests': {}}
    try:
        e = json.loads(text)
    except ValueError:
        res['error'] = {'code': 'bad-json', 'message': text[-500:]}
        return res
    res['error'] = e.get('error')
    r = e.get('result') or {}
    d = r.get('log_dir') or ''
    full = json.load(open(d + '/result.json')) if os.path.exists(d + '/result.json') else r
    for k in ('gaps', 'warnings', 'invalid', 'failures', 'annotations', 'seconds'):
        res[k] = full.get(k, r.get(k))
    for job in full.get('jobs') or []:
        t = res['tests'].setdefault(job['key'].split('/')[0], {'jobs': {}})
        legs = job.get('legs') or []
        if not legs:
            t['jobs'][job.get('name') or job['id']] = {'conclusion': N.norm_status(job.get('status')), 'steps': [],
                                                       'markers': {}, 'exit_codes': [], 'reason': job.get('reason', '')}
        for leg in legs:
            steps, marks, codes = [], {}, []
            for s in leg.get('steps') or []:
                steps.append([s.get('name'), N.norm_status(s.get('conclusion') or s.get('status')), s.get('seconds'), s.get('reason', '')])
                if s.get('outcome') == 'failure' and s.get('exit_code') not in (None, 0, -1):
                    codes.append(s['exit_code'])
                lp = os.path.join(d, s.get('log') or '')
                if s.get('log') and os.path.isfile(lp):
                    marks.update(N.markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            t['jobs'][leg.get('name') or job['id']] = {
                'conclusion': N.norm_status(leg.get('status')), 'reason': leg.get('reason', ''), 'error': leg.get('error', ''),
                'seconds': leg.get('seconds'), 'steps': steps, 'markers': marks, 'exit_codes': codes,
                'annotations': leg.get('annotations')}
    return res


def lci(side, binary, rnd, mode, *extra):
    work, env = clone(side, rnd)
    m, so, se = measure([binary, 'run', '--json', '--os-policy', 'strict'] + list(extra), work, env)
    res = dict(m, side=side, mode=mode, args=extra, **jobs_of(so))
    res['stderr'] = se[-1500:]
    dump(f'{side}-{mode}-r{rnd}.json', res)
    print(side, mode, rnd, m, len(res['tests']), 'workflows', json.dumps(res['error'])[:300], flush=True)
    return work, env


def each(side, binary, rnd, mode, *extra):
    work, env = clone(side, rnd)
    res = {}
    # lci refuses a run with --workflow while another workflow file is invalid: leave those two out of the clone.
    bad = [t['file'] for t in json.load(open(FX + '/suite.json'))['tests'] if t['expect'] == 'invalid']
    subprocess.run(['git', 'rm', '-q'] + ['.github/workflows/' + b for b in bad], cwd=work, check=True)
    subprocess.run(['git', 'commit', '-qm', 'suite-100 without the invalid files'], cwd=work, check=True, env=env)
    for t in json.load(open(FX + '/suite.json'))['tests']:
        if t['file'] in bad:
            continue
        m, so, _ = measure([binary, 'run', '--json', '--os-policy', 'strict', '--workflow', t['file']] + list(extra), work, env)
        res[t['file']] = dict(m, **jobs_of(so))
    dump(f'{side}-each-{mode}-r{rnd}.json', res)
    print(side, 'each', mode, rnd, round(sum(x['wall'] for x in res.values()), 1), 's', flush=True)


SLEEPERS = ('matrix-failfast', 'step-timeout', 'job-timeout')  # these wait 60 s and more on purpose


def fast(rnd, go, blood, n):
    """The suite without the sleepers and the invalid files: n runs of both binaries in turn, and small commands."""
    bad = [t['file'] for t in json.load(open(FX + '/suite.json'))['tests'] if t['expect'] == 'invalid' or t['slug'] in SLEEPERS]
    sides, res = {}, []
    for side, binary in (('go', go), ('blood', blood)):
        work, env = clone(side, rnd)
        subprocess.run(['git', 'rm', '-q'] + ['.github/workflows/' + b for b in bad], cwd=work, check=True)
        subprocess.run(['git', 'commit', '-qm', 'suite-100 fast set'], cwd=work, check=True, env=env)
        sides[side] = (binary, work, env)
    iso = ['run', '--json', '--os-policy', 'strict', '--isolate']
    cases = [('p4', iso + ['--no-cache', '--parallel', '4'], int(n)), ('p1', iso + ['--no-cache', '--parallel', '1'], 2),
             ('cached', iso + ['--parallel', '4'], 4), ('version', ['version'], 30), ('list', ['list', '--json'], 30), ('plan', ['plan', '--json'], 30)]
    for name, args, k in cases:
        for i in range(k):
            for side in (('go', 'blood') if i % 2 == 0 else ('blood', 'go')):
                binary, work, env = sides[side]
                m, so, _ = measure([binary] + args, work, env)
                r = dict(m, side=side, case=name, i=i)
                if args[0] == 'run':
                    j = jobs_of(so)
                    legs = [l for t in j['tests'].values() for l in t['jobs'].values()]
                    r['conclusions'] = {c: sum(l['conclusion'] == c for l in legs) for c in {l['conclusion'] for l in legs}}
                    r['cached'] = sum('cache' in (l.get('reason') or '') for l in legs)
                    r['error'] = (j['error'] or {}).get('message')
                    print(r, flush=True)
                res.append(r)
    dump(f'fast-r{rnd}.json', res)


if __name__ == '__main__':
    {'publish': publish, 'gh': gh, 'lci': lci, 'each': each, 'fast': fast}[sys.argv[1]](*sys.argv[2:])
