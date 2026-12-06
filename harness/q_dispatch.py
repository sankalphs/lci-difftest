#!/usr/bin/env python3
"""workflow_dispatch cases: GitHub (gh workflow run) vs lci (--event workflow_dispatch --inputs).

Usage: q_dispatch.py <fixture> <cases.json> [label ...]
cases.json: [{"label": "x", "workflow": "q.yml", "inputs": {"k": "v"}, "lci_args": []}, ...]
The fixture must be published (difftest.py publish/all). The workflow must have
run-name 'q ${{ inputs.case || ... }}' and a 'case' input, unless "no_case": true; then
the run is matched by run-name 'q workflow_dispatch'. Results go to out/<fixture>--<label>/.
"""
import calendar, json, os, subprocess, sys, tempfile, time, concurrent.futures as cf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402

FIX = None
_cfg = d.cfg
d.cfg = lambda name: _cfg(name.split('--')[0])


def trigger_gh(case, m):
    inputs = dict(case.get('inputs', {}))
    if not case.get('no_case') and not case.get('omit_case'):
        inputs.setdefault('case', case['label'])
    t0 = time.time()
    if case.get('via_api'):  # raw REST call, no gh client-side checks
        p = subprocess.run(['gh', 'api', '--method', 'POST',
                            f'repos/{d.REPO}/actions/workflows/{case["workflow"]}/dispatches', '--input', '-'],
                           input=json.dumps({'ref': m['branch'], 'inputs': inputs}), capture_output=True, text=True)
    else:
        p = subprocess.run(['gh', 'workflow', 'run', case['workflow'], '-R', d.REPO, '--ref', m['branch'], '--json'],
                           input=json.dumps(inputs), capture_output=True, text=True)
    return p.returncode, (p.stderr + p.stdout).strip(), t0


def find_run(case, m, t0, timeout=1800):
    title = case.get('title') or ('q workflow_dispatch' if case.get('no_case') else 'q ' + case['label'])
    end = time.time() + timeout
    while time.time() < end:
        runs = d.api(f'repos/{d.REPO}/actions/runs?event=workflow_dispatch&branch={m["branch"]}&per_page=50')['workflow_runs']
        for r in runs:
            created = calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ'))
            if r['display_title'] == title and r['head_sha'] == m['sha'] and created >= t0 - 30 \
                    and r['path'].endswith(case['workflow']):
                if r['status'] == 'completed':
                    return r
                break
        time.sleep(15)
    raise TimeoutError(case['label'])


def gh_case(pseudo, case, m):
    code, msg, t0 = trigger_gh(case, m)
    res = {'runs': [], 'jobs': {}, 'dispatch': {'exit': code, 'msg': msg}}
    if code == 0:
        r = find_run(case, m, t0)
        res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['html_url']})
        jobs = d.api(f'repos/{d.REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']
        wf = os.path.basename(r['path'])
        for j in jobs:
            log = ''
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = d.sh(['gh', 'api', '--allow-escape-sequences', f'repos/{d.REPO}/actions/jobs/{j["id"]}/logs'])
                except subprocess.CalledProcessError:
                    log = ''
            marks, codes = {}, []
            for line in log.splitlines():
                line = d.TS.sub('', line.rstrip('\r'))
                mm = d.MARK.match(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                ee = d.EXIT.search(line)
                if ee:
                    codes.append(int(ee.group(1)))
            res['jobs'][wf + '/' + j['name']] = {'conclusion': j['conclusion'], 'os': d.job_os(j.get('labels') or []),
                                                 'labels': j.get('labels'),
                                                 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []],
                                                 'markers': marks, 'exit_codes': codes, 'url': j['html_url']}
            open(os.path.join(d.out_dir(pseudo), 'gh-' + str(j['id']) + '.log'), 'w', encoding='utf-8').write(log)
    json.dump(res, open(os.path.join(d.out_dir(pseudo), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', pseudo, 'dispatch', code, msg[:120], len(res['jobs']), 'jobs', flush=True)


def lci_args(pseudo, case):
    inputs = dict(case.get('inputs', {}))
    if not case.get('no_case') and not case.get('omit_case'):
        inputs.setdefault('case', case['label'])
    f = os.path.join(d.out_dir(pseudo), 'inputs.json')
    json.dump(inputs, open(f, 'w', encoding='utf-8'))
    args = ['--event', 'workflow_dispatch', '--workflow', case['workflow']]
    if inputs:
        args += ['--inputs', '@' + f]
    return args + case.get('lci_args', []), f


def win_case(pseudo, case, m):
    args, _ = lci_args(pseudo, case)
    out = os.path.join(d.out_dir(pseudo), 'windows.json')
    work = os.path.join(tempfile.gettempdir(), 'q-dispatch-work', pseudo)
    env = dict(os.environ, DIFFTEST_WORK=work,
               PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    subprocess.run([sys.executable, os.path.join(d.ROOT, 'harness', 'local.py'), d.URL, m['branch'], m['sha'], out]
                   + args, check=True, env=env)
    print('win', pseudo, 'done', flush=True)


def linux_case(pseudo, case, m):
    args, f = lci_args(pseudo, case)
    args = [('--inputs' if a == '--inputs' else ('@' + d.wsl_path(f) if a.startswith('@') else a)) for a in args]
    out = d.wsl_path(os.path.join(d.out_dir(pseudo), 'linux.json'))
    script = d.wsl_path(os.path.join(d.ROOT, 'harness', 'local.py'))
    q = ' '.join("'" + a + "'" for a in args)
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/q-dispatch-work/{pseudo}; cd ~; '
           f"python3 '{script}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {q}")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', pseudo, 'done', flush=True)


def main():
    fixture, cases_file = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    cases = [c for c in json.load(open(cases_file, encoding='utf-8')) if not only or c['label'] in only]
    m = d.meta(fixture)
    pseudos = []
    for c in cases:
        p = fixture + '--' + c['label']
        pseudos.append(p)
        json.dump(m, open(os.path.join(d.out_dir(p), 'meta.json'), 'w'), indent=1)
    with cf.ThreadPoolExecutor(5) as ex:
        futs = [ex.submit(gh_case, p, c, m) for p, c in zip(pseudos, cases)]

        def seq(fn):
            for p, c in zip(pseudos, cases):
                try:
                    fn(p, c, m)
                except Exception as e:
                    print('ERROR', fn.__name__, p, e, flush=True)
        futs += [ex.submit(seq, win_case), ex.submit(seq, linux_case)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e, flush=True)
    for p, c in zip(pseudos, cases):
        try:
            d.compare(p)
            g = json.load(open(os.path.join(d.out_dir(p), 'gh.json'), encoding='utf-8'))['dispatch']
            rep = os.path.join(d.out_dir(p), 'report.md')
            txt = open(rep, encoding='utf-8').read()
            head = f'Case {c["label"]}: inputs {json.dumps(c.get("inputs", {}))}\nGitHub dispatch exit {g["exit"]}: {g["msg"][:300]}\n\n'
            open(rep, 'w', encoding='utf-8').write(head + txt)
            print(head, flush=True)
        except Exception as e:
            print('ERROR compare', p, e, flush=True)


if __name__ == '__main__':
    main()
