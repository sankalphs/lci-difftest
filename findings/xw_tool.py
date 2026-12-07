"""XW: per-file lci runs, GitHub collection and compare for step-level fuzz fixtures.

  python harness/difftest.py publish <fx>
  python findings/xw_tool.py local <fx> windows [policy] [glob]
  python findings/xw_tool.py wsl <fx> [policy] [glob]
  python findings/xw_tool.py gh <fx>
  python findings/xw_tool.py cmp <fx> [sides]        write out/<fx>/xw-report.md

Like xk_tool, but it also keeps the step list (name, conclusion) of every job, and compares
markers with JSON parts normalized (sorted keys), job conclusions, run conclusion vs exit code,
and the step list (posts of composite steps are dropped: #200).
"""
import concurrent.futures as cf, fnmatch, json, os, re, shutil, subprocess, sys, tempfile, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_tool  # noqa: E402

ROOT = xi_tool.ROOT
REPO = xi_tool.REPO
marks = xi_tool.marks
out = xi_tool.out
api = xi_tool.api
LINUX_PATH = xi_tool.LINUX_PATH


def run_file(name, src, f, policy):
    d = tempfile.mkdtemp(prefix='xw-')
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f and not g.startswith('_'):
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        args = ['lci', 'run', '--json', '--no-cache', '--os-policy', policy, '--parallel', '3']
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        e = j.get('error') or {}
        rec = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
               'raw': j.get('raw', ''), 'legs': []}
        r = j.get('result') or {}
        full = {}
        if r.get('log_dir') and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
            full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
        for jb in full.get('jobs', r.get('jobs', [])) or []:
            legs = jb.get('legs') or [{'index': None, 'name': jb.get('name'), 'status': jb.get('status'),
                                       'reason': jb.get('reason', ''), 'error': jb.get('error', ''), 'steps': []}]
            for lg in legs:
                mk, steps = {}, []
                for st in lg.get('steps') or []:
                    steps.append([st.get('name'), st.get('status'), st.get('outcome'), st.get('conclusion'),
                                  (st.get('error') or '')[:200]])
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        mk.update(marks(open(lp, encoding='utf-8', errors='replace').read()))
                rec['legs'].append({'job': jb.get('id'), 'name': lg.get('name'), 'status': lg.get('status'),
                                    'reason': lg.get('reason', ''), 'error': (lg.get('error') or '')[:300],
                                    'markers': mk, 'steps': steps})
        return f, rec
    finally:
        shutil.rmtree(d, ignore_errors=True)


def local(name, side, policy='all', pat='*'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows'))
                 if not f.startswith('_') and fnmatch.fnmatch(f, pat))
    p = os.path.join(out(name), f'xw-{side}.json')
    res = json.load(open(p, encoding='utf-8')) if pat != '*' and os.path.exists(p) else {}
    with cf.ThreadPoolExecutor(2) as ex:
        for f, rec in ex.map(lambda f: run_file(name, src, f, policy), wfs):
            res[f] = rec
            print(side, f, rec['exit'], rec['code'], rec['error'][:120], len(rec['legs']), 'legs', flush=True)
    json.dump(res, open(p, 'w', encoding='utf-8'), indent=1)


def wsl(name, policy='all', pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/xw_tool.py'
    cmd = f"export PATH={LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' '{pat}'"
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh(name, timeout=3600):
    m = json.load(open(os.path.join(out(name), 'meta.json')))
    t0 = time.time()
    while True:
        runs = api(f'repos/{REPO}/actions/runs?head_sha={m["sha"]}&per_page=100')['workflow_runs']
        if runs and time.time() - m['pushed'] > 60 and all(r['status'] == 'completed' for r in runs):
            break
        if time.time() - t0 > timeout:
            break
        time.sleep(20)
    res, allj = {}, []
    for r in runs:
        wf = os.path.basename(r['path'])
        jobs = api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']
        res[wf] = {'run': r['id'], 'url': r['html_url'], 'conclusion': r['conclusion'], 'legs': []}
        allj += [(wf, j) for j in jobs]

    def fetch(item):
        wf, j = item
        log = ''
        if j.get('conclusion') not in ('skipped', None):
            for _ in range(5):
                try:
                    p = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'], capture_output=True,
                                       text=True, encoding='utf-8', errors='replace')
                except OSError:
                    time.sleep(10)
                    continue
                if p.returncode == 0:
                    log = p.stdout
                    break
                time.sleep(5)
        return wf, {'name': j['name'], 'id': j['id'], 'status': j['conclusion'], 'markers': marks(log),
                    'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []]}

    with cf.ThreadPoolExecutor(3) as ex:
        for wf, rec in ex.map(fetch, allj):
            res[wf]['legs'].append(rec)
    json.dump(res, open(os.path.join(out(name), 'xw-gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', name, sum(len(v['legs']) for v in res.values()), 'jobs in', len(res), 'runs')


SHA = re.compile(r'\b[0-9a-f]{40}\b')


def norm_val(v):
    parts = SHA.sub('SHA', v).split('|')
    res = []
    for p in parts:
        if p.startswith('{') or p.startswith('['):
            try:
                p = json.dumps(json.loads(p), sort_keys=True, separators=(',', ':'))
            except Exception:
                p = 'BADJSON:' + p
        res.append(p)
    return '|'.join(res)


ST = {'failed': 'failure', 'passed': 'success'}


def run_concl(rec):
    if rec['exit'] == 0:
        return 'success'
    if rec['code'] == 'run.job_failed' or rec['exit'] == 1:
        return 'failure'
    return f'error:{rec["exit"]}:{rec["code"]}'


def step_list(steps, comps, gh_side):
    """Main and post steps by name (lci: conclusion, as GitHub's API); drop Set up/Complete job,
    posts of composite steps (#200) and of checkout steps (no post in the shim, ADR 0040).
    comps holds the ids of composite and checkout steps."""
    res = []
    for s in steps:
        n, c = s[0], (s[1] if gh_side else s[3])
        if gh_side and n in ('Set up job', 'Complete job'):
            continue
        if n.startswith('Post '):
            base = n[5:]
            if base in comps or not base.startswith('s') or base.startswith('Run actions/checkout'):
                continue
        res.append(f'{n}={c}')
    return res


def cmp(name, sides='windows,linux'):
    d = out(name)
    ghr = json.load(open(os.path.join(d, 'xw-gh.json'), encoding='utf-8'))
    mp = os.path.join(ROOT, 'fixtures', name, 'xw-meta.json')
    meta = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {'cases': {}}
    lines = [f'# {name} (xw_tool cmp)', '']
    summary = {}
    for side in sides.split(','):
        p = os.path.join(d, f'xw-{side}.json')
        if not os.path.exists(p):
            continue
        loc = json.load(open(p, encoding='utf-8'))
        lines += [f'## {side}', '']
        nd = 0
        for wf in sorted(set(ghr) | set(loc)):
            g, l = ghr.get(wf), loc.get(wf)
            if g is None or l is None:
                lines.append(f'- {wf}: only on {"lci" if g is None else "GitHub"}')
                nd += 1
                continue
            diffs = []
            rc = run_concl(l)
            if rc != g['conclusion']:
                diffs.append(f'RUN GitHub={g["conclusion"]} lci={rc} ({l["error"][:150]})')
            gl = {x['name']: x for x in g['legs']}
            ll = {x['job']: x for x in l['legs']}
            for job in sorted(set(gl) | set(ll)):
                a, b = gl.get(job), ll.get(job)
                if a is None or b is None:
                    diffs.append(f'JOB {job} only on {"lci" if a is None else "GitHub"}')
                    continue
                if a['status'] != ST.get(b['status'], b['status']):
                    diffs.append(f'JOB {job}: GitHub={a["status"]} lci={b["status"]} {b["error"][:150]}')
                gm, lm = a['markers'], b['markers']
                for k in sorted(set(gm) | set(lm)):
                    x = norm_val(gm[k]) if k in gm else None
                    y = norm_val(lm[k]) if k in lm else None
                    if x != y:
                        diffs.append(f'MARK {k}:\n      GitHub={x}\n      lci   ={y}')
                comps = {sid for sid, kd in meta['cases'].get(job, []) if kd in ('comp', 'checkout')}
                gs, ls = step_list(a['steps'], comps, True), step_list(b['steps'], comps, False)
                if gs != ls:
                    diffs.append(f'STEPS {job}:\n      GitHub={gs}\n      lci   ={ls}')
            if diffs:
                lines.append(f'- **{wf}** ({g.get("url")}):')
                lines += ['  - ' + x for x in diffs]
                nd += len(diffs)
        summary[side] = nd
        if not nd:
            lines.append('- MATCH')
        lines.append('')
    open(os.path.join(d, 'xw-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('summary', summary)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp}[cmd](name, *sys.argv[3:])
