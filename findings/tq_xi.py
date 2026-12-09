"""TQ copy of xi_tool.py: local/wsl results and xi-report.md go to out/tq-main/<fx>/ (xi-gh.json copied from out/<fx>/);
main build (TQ_LCI or tq-bin), private state, one file at a time, --parallel 1.
XI: per-file lci runs, GitHub collection and compare for matrix fuzz fixtures.

  python harness/difftest.py publish <fx>            (push branch fx/<fx>, writes out/<fx>/meta.json)
  python findings/xi_tool.py local <fx> windows [policy]   lci per workflow file on this host
  python findings/xi_tool.py wsl <fx> [policy]             the same in WSL (writes xi-linux.json)
  python findings/xi_tool.py gh <fx>                       GitHub runs of the published sha (all jobs, logs)
  python findings/xi_tool.py cmp <fx>                      write out/<fx>/xi-report.md

Every local run copies the fixture with only one workflow file, commits it on branch fx/<fx>
(no remote), and runs `lci run --json --no-cache --os-policy <policy> --parallel 4` (policy: all).
Marker: DIFF::<case>.<job-index>=<job-total>|<github.job>|<toJSON(matrix)>.
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
TS = re.compile(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ')
LINUX_PATH = '$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'


def out(name):
    d = os.path.join(ROOT, 'out', 'tq-main', name)
    os.makedirs(d, exist_ok=True)
    src = os.path.join(ROOT, 'out', name, 'xi-gh.json')
    if not os.path.exists(os.path.join(d, 'xi-gh.json')) and os.path.exists(src):
        shutil.copy(src, os.path.join(d, 'xi-gh.json'))
    return d


def marks(text):
    res = {}
    for line in text.splitlines():
        line = TS.sub('', line.rstrip('\r'))
        m = MARK.match(line)
        if m:
            res[m.group(1)] = m.group(2)
    return res


def run_file(name, src, f, policy):
    d = tempfile.mkdtemp(prefix='tq-xi-')
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f:
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        args = [os.environ.get('TQ_LCI', 'lci'), 'run', '--json', '--no-cache', '--os-policy', policy, '--parallel', '1']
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
                mk = {}
                for st in lg.get('steps') or []:
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        mk.update(marks(open(lp, encoding='utf-8', errors='replace').read()))
                rec['legs'].append({'job': jb.get('id'), 'index': lg.get('index'), 'name': lg.get('name'),
                                    'status': lg.get('status'), 'reason': lg.get('reason', ''),
                                    'error': (lg.get('error') or '')[:300], 'markers': mk})
        return f, rec
    finally:
        shutil.rmtree(d, ignore_errors=True)


def local(name, side, policy='all'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(os.listdir(os.path.join(src, '.github', 'workflows')))
    res = {}
    with cf.ThreadPoolExecutor(1) as ex:
        for f, rec in ex.map(lambda f: run_file(name, src, f, policy), wfs):
            res[f] = rec
            print(side, f, rec['exit'], rec['code'], rec['error'][:120], len(rec['legs']), 'legs', flush=True)
    json.dump(res, open(os.path.join(out(name), f'xi-{side}.json'), 'w', encoding='utf-8'), indent=1)


def wsl(name, policy='all'):
    script = '/mnt/d/Coding/lci-difftest/findings/tq_xi.py'
    src = '/mnt/c' + os.environ['TEMP'].replace('\\', '/')[2:] + '/tq-bin/lci-linux'
    cmd = (f"[ -x /tmp/tq-bin/lci ] || {{ mkdir -p /tmp/tq-bin && cp '{src}' /tmp/tq-bin/lci && chmod +x /tmp/tq-bin/lci; }}; "
           f"export PATH=/tmp/tq-bin:{LINUX_PATH}; export TQ_LCI=/tmp/tq-bin/lci; "
           "export LCI_STATE_DIR=/var/tmp/tq-state/state LCI_TOOL_CACHE=/var/tmp/tq-state/tools LCI_ACTIONS_DIR=/var/tmp/tq-state/actions; "
           f"cd /tmp; python3 '{script}' local '{name}' linux '{policy}'")
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def api(path):
    return json.loads(subprocess.run(['gh', 'api', path], capture_output=True, text=True, check=True,
                                     encoding='utf-8').stdout)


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
    res = {}
    allj = []
    for r in runs:
        wf = os.path.basename(r['path'])
        jobs, page = [], 1
        while True:
            jj = api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&page={page}&filter=latest')['jobs']
            jobs += jj
            if len(jj) < 100:
                break
            page += 1
        res[wf] = {'run': r['id'], 'url': r['html_url'], 'conclusion': r['conclusion'], 'legs': []}
        for j in jobs:
            allj.append((wf, j))

    def fetch(item):
        wf, j = item
        log, ann = '', []
        if j.get('conclusion') not in ('skipped', None):
            p = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'], capture_output=True,
                               text=True, encoding='utf-8', errors='replace')
            log = p.stdout
        mk = marks(log)
        if not mk:
            try:
                ann = [a.get('message', '')[:300] for a in api(f'repos/{REPO}/check-runs/{j["id"]}/annotations')]
            except subprocess.CalledProcessError:
                pass
        return wf, {'name': j['name'], 'id': j['id'], 'status': j['conclusion'], 'markers': mk, 'annotations': ann,
                    'steps': [s['name'] for s in j.get('steps') or []]}

    with cf.ThreadPoolExecutor(8) as ex:
        for wf, rec in ex.map(fetch, allj):
            res[wf]['legs'].append(rec)
    for r in runs:  # runs refused at load have no jobs: keep their annotations
        wf = os.path.basename(r['path'])
        if not res[wf]['legs']:
            try:
                cs = api(f'repos/{REPO}/check-suites/{r["check_suite_id"]}/check-runs')['check_runs']
                res[wf]['check_runs'] = [c['name'] for c in cs]
            except Exception:
                pass
    json.dump(res, open(os.path.join(out(name), 'xi-gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', name, sum(len(v['legs']) for v in res.values()), 'jobs in', len(res), 'runs')


def legmap(legs):
    """case -> {index: (total, matrix, name, status)} and case -> [names without marker]."""
    cases, bare = {}, {}
    for lg in legs:
        got = False
        for k, v in lg['markers'].items():
            case, _, idx = k.rpartition('.')
            parts = v.split('|', 2)
            total, mj = (parts[0], parts[2]) if len(parts) == 3 else ('', v)
            try:  # sorted keys (ADR 0117), but types kept (1 vs 1.0 vs true)
                mv = json.dumps(json.loads(mj), sort_keys=True, ensure_ascii=False)
            except Exception:
                mv = mj if len(parts) != 3 else 'BADJSON:' + mj
            st = {'failed': 'failure', 'passed': 'success'}.get(lg['status'], lg['status'])
            cases.setdefault(case, {}).setdefault(int(idx), []).append((total, mv, lg['name'], st))
            got = True
        if not got:
            case = (lg.get('job') or lg['name'].split(' ')[0])
            bare.setdefault(case, []).append(f"{lg['name']}={lg['status']}")
    return cases, bare


def cmp(name):
    d = out(name)
    ghr = json.load(open(os.path.join(d, 'xi-gh.json'), encoding='utf-8'))
    lines = [f'# {name} (xi_tool cmp)', '']
    summary = {}
    for side in ('windows', 'linux'):
        p = os.path.join(d, f'xi-{side}.json')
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
            gc, gb = legmap(g['legs'])
            lc, lb = legmap(l['legs'])
            diffs = []
            if not g['legs'] and l['ok'] is not False and not l['code']:
                diffs.append(f'GitHub run {g["conclusion"]} with no jobs (refused); lci exit {l["exit"]} ok')
            if g['legs'] and l['code'] and l['code'] != 'run.job_failed':
                diffs.append(f'lci error {l["code"]}: {l["error"][:200]}; GitHub run {g["conclusion"]}')
            for case in sorted(set(gc) | set(lc) | set(gb) | set(lb)):
                a, b = gc.get(case, {}), lc.get(case, {})
                if sorted(gb.get(case, [])) != sorted(lb.get(case, [])):
                    diffs.append(f'{case}: unmarked legs GitHub={gb.get(case)} lci={lb.get(case)}')
                na, nb = sum(len(v) for v in a.values()), sum(len(v) for v in b.values())
                if na != nb:
                    diffs.append(f'{case}: leg count GitHub={na} lci={nb}')
                for i in sorted(set(a) | set(b)):
                    xs, ys = a.get(i), b.get(i)
                    if xs is None or ys is None or len(xs) != 1 or len(ys) != 1:
                        diffs.append(f'{case}.{i}: GitHub={xs} lci={ys}')
                        continue
                    x, y = xs[0], ys[0]
                    if x != y:
                        parts = [f'{lbl} GitHub={xv!r} lci={yv!r}' for lbl, xv, yv in
                                 zip(('total', 'matrix', 'name', 'status'), x, y) if xv != yv]
                        diffs.append(f'{case}.{i}: ' + '; '.join(parts))
            if diffs:
                lines.append(f'- **{wf}** (GitHub {g.get("url")}):')
                lines += ['  - ' + x for x in diffs]
                nd += len(diffs)
        summary[side] = nd
        if not nd:
            lines.append('- MATCH')
        lines.append('')
    open(os.path.join(d, 'xi-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))
    print('summary', summary)


def errs(name):
    """GitHub's error text of runs refused with no jobs (from the public run page)."""
    import html, urllib.request
    p = os.path.join(out(name), 'xi-gh.json')
    ghr = json.load(open(p, encoding='utf-8'))
    for wf, r in sorted(ghr.items()):
        if r['legs']:
            continue
        t = urllib.request.urlopen(r['url']).read().decode('utf-8', 'replace')
        s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
        i = s.find('Invalid workflow file')
        if i < 0:
            i = s.find('Error when evaluating')
        msg = s[i:i + 600] if i >= 0 else '?'
        r['error'] = msg.split(' Show more')[0][:400]
        print(wf, r['error'])
    json.dump(ghr, open(p, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp, 'errs': errs}[cmd](name, *rest)
