#!/usr/bin/env python3
"""workflow_run difftest: GitHub downstream runs vs lci replays (Windows + WSL).

Usage (from D:\\Coding\\lci-difftest, after `difftest.py all x-wr`):
  x_wfrun.py gh <fixture>        wait for and collect the GitHub downstream (workflow_run) runs
  x_wfrun.py lci <fixture>       run the lci replays on Windows and in WSL
  x_wfrun.py compare <fixture>   write out/<fixture>-wfrun/report.md
  x_wfrun.py local <branch> <sha> <plan.json> <out.json>   (host side, used by `lci`)
Downstream files are .github/workflows/xdn-*.yml; run-name "xdn <upstream name> | <action>".
Replay modes: local (lci run, then --workflow-run <lci id>), ghid (--workflow-run <GitHub id>,
Windows only: WSL has no gh), file (--event-file with the payload that GitHub gave the downstream).
"""
import calendar, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
EVJ = re.compile(r'^EVENTJSON::(.*)$')
CHAIN_FROM = {'x-wr': 'xup-ci.yml', 'x-min-wr': 'xup-b.yml'}


def upstreams(fixture):
    d = os.path.join(os.path.dirname(HERE), 'fixtures', fixture, '.github', 'workflows')
    return sorted(f for f in os.listdir(d) if f.startswith('xup-'))


def norm_status(s):
    s = (s or '').lower()
    return {'passed': 'success', 'ok': 'success', 'failed': 'failure'}.get(s, s)


# ---------------------------------------------------------------- host side
def lci_run(work, args):
    cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--no-cache'] + args
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'cmd': cmd[1:], 'exit': p.returncode, 'error': None, 'run_id': '', 'jobs': {}, 'plan_notes': []}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        return res
    res['error'] = env.get('error')
    r = env.get('result') or {}
    res['run_id'] = r.get('run_id', '')
    res['replay'] = r.get('replay')
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res['jobs'][wf + '/' + (job.get('name') or job['id'])] = {
                'conclusion': norm_status(job.get('status')), 'reason': job.get('reason', ''), 'markers': {}}
            continue
        for leg in legs:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.rstrip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
                'conclusion': norm_status(leg.get('status')), 'reason': leg.get('reason', ''), 'markers': marks}
    return res


def local(branch, sha, plan_file, out):
    url = 'https://github.com/sankalphs/lci-difftest.git'
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'x-wfrun-work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, branch.replace('/', '_') + '-' + sha[:8])
    if os.path.exists(work):
        def _rw(func, path, _exc):
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(work, onerror=_rw)
    subprocess.run(['git', 'clone', '-q', '--branch', branch, url, work], check=True)
    subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
    subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
    subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], check=True)
    results = {}
    for step in json.load(open(plan_file, encoding='utf-8')):
        args = []
        for a in step['args']:
            if a.startswith('@RUN:'):
                a = results.get(a[5:], {}).get('run_id') or 'missing-run'
            args.append(a)
        t0 = time.time()
        results[step['label']] = lci_run(work, args)
        results[step['label']]['seconds'] = round(time.time() - t0, 1)
        print('step', step['label'], results[step['label']]['exit'], flush=True)
    json.dump({'host': sys.platform, 'steps': results}, open(out, 'w', encoding='utf-8'), indent=1)


# ---------------------------------------------------------------- GitHub side
def gh_collect(fixture):
    import difftest as d
    m = d.meta(fixture)
    od = d.out_dir(fixture + '-wfrun')
    ups = [r for r in d.api(f'repos/{d.REPO}/actions/runs?branch={m["branch"]}&per_page=50')['workflow_runs']
           if r['head_sha'] == m['sha']]
    t0 = min(calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ')) for r in ups)
    stable, last = 0, None
    while True:
        ups = [r for r in d.api(f'repos/{d.REPO}/actions/runs?branch={m["branch"]}&per_page=50')['workflow_runs']
               if r['head_sha'] == m['sha']]
        downs = [r for r in d.api(f'repos/{d.REPO}/actions/runs?event=workflow_run&per_page=100')['workflow_runs']
                 if '/xdn-' in r['path'] and calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ')) >= t0 - 5]
        busy = [r for r in ups + downs if r['status'] != 'completed']
        key = (len(downs), len(busy))
        stable = stable + 1 if not busy and key == last else 0
        last = key
        print('gh poll', len(ups), 'up', len(downs), 'down', len(busy), 'busy', flush=True)
        if stable >= 2:
            break
        time.sleep(45)
    res = {'upstream': {os.path.basename(r['path']): {'id': r['id'], 'name': r['name'], 'conclusion': r['conclusion'],
                                                      'display_title': r['display_title'], 'url': r['html_url']}
                        for r in ups},
           'downstream': []}
    for r in downs:
        jobs = d.api(f'repos/{d.REPO}/actions/runs/{r["id"]}/jobs?per_page=100')['jobs']
        rec = {'id': r['id'], 'path': r['path'], 'wf': os.path.basename(r['path']), 'title': r['display_title'],
               'conclusion': r['conclusion'], 'head_branch': r['head_branch'], 'url': r['html_url'], 'jobs': {}}
        for j in jobs:
            log, marks = '', {}
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = d.sh(['gh', 'api', '--allow-escape-sequences', f'repos/{d.REPO}/actions/jobs/{j["id"]}/logs'])
                except subprocess.CalledProcessError:
                    log = ''
            for line in log.splitlines():
                line = d.TS.sub('', line.rstrip('\r'))
                mm = MARK.match(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                ee = EVJ.match(line)
                if ee and 'ubuntu' in j['name'] and 'payload' not in rec:
                    pf = os.path.join(od, f'event-{r["id"]}.json')
                    open(pf, 'w', encoding='utf-8').write(ee.group(1))
                    rec['payload'] = pf
            rec['jobs'][rec['wf'] + '/' + j['name']] = {'conclusion': j['conclusion'], 'markers': marks, 'url': j['html_url']}
        res['downstream'].append(rec)
    json.dump(res, open(os.path.join(od, 'gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', len(res['downstream']), 'downstream runs')


# ---------------------------------------------------------------- lci side
def plans(fixture, host):
    import difftest as d
    g = json.load(open(os.path.join(d.out_dir(fixture + '-wfrun'), 'gh.json'), encoding='utf-8'))
    steps = []
    for u in upstreams(fixture):
        lab = 'up-' + u
        steps.append({'label': lab, 'args': ['--workflow', u]})
        steps.append({'label': 'local-' + u, 'args': ['--workflow-run', '@RUN:' + lab]})
    steps.append({'label': 'local-chain', 'args': ['--workflow-run', '@RUN:local-' + CHAIN_FROM[fixture]]})
    if host == 'win':
        for u in upstreams(fixture):
            if u in g['upstream']:
                steps.append({'label': 'ghid-' + u, 'args': ['--workflow-run', str(g['upstream'][u]['id'])]})
    for r in g['downstream']:
        if r.get('payload'):
            pf = r['payload'] if host == 'win' else d.wsl_path(r['payload'])
            steps.append({'label': f'file-{r["id"]}', 'args': ['--event-file', pf, '--workflow', r['wf']]})
    return steps


def run_lci(fixture):
    import difftest as d
    m = d.meta(fixture)
    od = d.out_dir(fixture + '-wfrun')
    import concurrent.futures as cf

    def win():
        pf = os.path.join(od, 'plan-win.json')
        json.dump(plans(fixture, 'win'), open(pf, 'w', encoding='utf-8'), indent=1)
        env = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
        subprocess.run([sys.executable, os.path.abspath(__file__), 'local', m['branch'], m['sha'], pf,
                        os.path.join(od, 'windows.json')], check=True, env=env)

    def lin():
        pf = os.path.join(od, 'plan-linux.json')
        json.dump(plans(fixture, 'linux'), open(pf, 'w', encoding='utf-8'), indent=1)
        cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/x-wfrun-work; cd ~; '
               f"python3 '{d.wsl_path(os.path.abspath(__file__))}' local '{m['branch']}' '{m['sha']}' "
               f"'{d.wsl_path(pf)}' '{d.wsl_path(os.path.join(od, 'linux.json'))}'")
        subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                       env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    with cf.ThreadPoolExecutor(2) as ex:
        for f in [ex.submit(win), ex.submit(lin)]:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e, flush=True)


# ---------------------------------------------------------------- compare
def compare(fixture):
    import difftest as d
    od = d.out_dir(fixture + '-wfrun')
    g = json.load(open(os.path.join(od, 'gh.json'), encoding='utf-8'))
    up_name = {u: v['name'] for u, v in g['upstream'].items()}
    lines = ['# workflow_run compare ' + fixture, '', '## GitHub upstream runs', '']
    for u, v in sorted(g['upstream'].items()):
        lines.append(f'- {u}: name `{v["name"]}` conclusion {v["conclusion"]} title `{v["display_title"]}` {v["url"]}')
    lines += ['', '## GitHub downstream runs', '']
    for r in sorted(g['downstream'], key=lambda r: (r['wf'], r['title'])):
        lines.append(f'- {r["wf"]} `{r["title"]}` {r["conclusion"]} head_branch={r["head_branch"]} {r["url"]}')
    ignore = {'HS', 'HCID', 'ATTEMPT'}  # equal-by-construction checks are printed but ids differ per run? keep HS
    ignore = set()
    for host, osname in (('windows', 'windows-latest'), ('linux', 'ubuntu-latest')):
        p = os.path.join(od, host + '.json')
        if not os.path.exists(p):
            lines += ['', f'## {host}: no result']
            continue
        L = json.load(open(p, encoding='utf-8'))['steps']
        lines += ['', f'## {host}', '']

        def gh_jobs(runs):
            out = {}
            for r in runs:
                for k, j in r['jobs'].items():
                    if osname in k:
                        out[k] = j
            return out

        def diff(label, ghj, lres):
            lj = {k: v for k, v in lres['jobs'].items() if osname in k}
            if lres.get('error'):
                lines.append(f'- **{label}**: lci error {json.dumps(lres["error"])[:400]}')
            n = 0
            for k in sorted(set(ghj) | set(lj)):
                a, b = ghj.get(k), lj.get(k)
                ga = a['conclusion'] if a else 'not-run'
                lb = b['conclusion'] if b else 'not-run'
                if lb in ('', None):
                    lb = 'not-run'
                if ga != lb and not (ga == 'not-run' and lb == 'skipped'):  # #39
                    lines.append(f'- {label} {k}: conclusion GitHub {ga} / lci {lb} {(b or {}).get("reason", "")}')
                    n += 1
                if a and b:
                    for mk in sorted(set(a['markers']) | set(b['markers'])):
                        va, vb = a['markers'].get(mk, '<none>'), b['markers'].get(mk, '<none>')
                        if va != vb:
                            lines.append(f'- {label} {k} {mk}: GitHub `{va[:300]}` / lci `{vb[:300]}`')
                            n += 1
            if not n:
                lines.append(f'- {label}: MATCH ({len(lj)} jobs)')
        for u in upstreams(fixture):
            name = up_name.get(u)
            runs = [r for r in g['downstream'] if r['title'].startswith('xdn ' + str(name) + ' | completed')]
            for mode in ('local', 'ghid'):
                lr = L.get(f'{mode}-{u}')
                if lr:
                    diff(f'{mode} {u}', gh_jobs(runs), lr)
        lr = L.get('local-chain')
        if lr:
            want = 'xdn xdn ' + str(up_name.get(CHAIN_FROM[fixture])) + ' | completed | completed'
            runs = [r for r in g['downstream'] if r['title'] == want]
            diff('local chain (upstream x-dn all of x-up red)', gh_jobs(runs[:1]), lr)
        for r in g['downstream']:
            lr = L.get(f'file-{r["id"]}')
            if lr:
                diff(f'file {r["wf"]} `{r["title"]}`', gh_jobs([r]), lr)
    open(os.path.join(od, 'report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'local':
        local(*sys.argv[2:6])
    elif cmd == 'gh':
        gh_collect(sys.argv[2])
    elif cmd == 'lci':
        run_lci(sys.argv[2])
    elif cmd == 'compare':
        compare(sys.argv[2])
