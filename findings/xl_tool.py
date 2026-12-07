"""XL (copy of xi_tool.py, cmp by OS): per-file lci runs, GitHub collection and compare for matrix fuzz fixtures.

  python harness/difftest.py publish <fx>            (push branch fx/<fx>, writes out/<fx>/meta.json)
  python findings/xl_tool.py local <fx> windows [policy]   lci per workflow file on this host
  python findings/xl_tool.py wsl <fx> [policy]             the same in WSL (writes xl-linux.json)
  python findings/xl_tool.py gh <fx>                       GitHub runs of the published sha (all jobs, logs)
  python findings/xl_tool.py cmp <fx>                      write out/<fx>/xl-report.md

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
    d = os.path.join(ROOT, 'out', name)
    os.makedirs(d, exist_ok=True)
    return d


def marks(text):
    res = {}
    for line in text.splitlines():
        line = TS.sub('', line.rstrip('\r'))
        m = MARK.match(line)
        if m:
            k, n = m.group(1), 2
            while k in res:
                k, n = '%s#%d' % (m.group(1), n), n + 1
            res[k] = m.group(2)
    return res


WARN = re.compile(r'^##\[(warning|error|notice)\](.*)$')


def warns(text):
    res = []
    for line in text.splitlines():
        m = WARN.match(TS.sub('', line.rstrip(chr(13))))
        if m and 'Process completed with exit code' not in m.group(2):
            res.append(m.group(1) + ': ' + m.group(2)[:200])
    return res


def run_file(name, src, f, policy):
    d = tempfile.mkdtemp(prefix='xl-')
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
        args = ['lci', 'run', '--json', '--no-cache', '--os-policy', policy, '--parallel', '4']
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
                txt = ''
                for st in lg.get('steps') or []:
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        txt += open(lp, encoding='utf-8', errors='replace').read() + chr(10)
                mk = marks(txt)
                rec['legs'].append({'warns': warns(txt), 'job': jb.get('id'), 'index': lg.get('index'), 'name': lg.get('name'),
                                    'status': lg.get('status'), 'reason': lg.get('reason', ''),
                                    'error': (lg.get('error') or '')[:300], 'markers': mk})
        return f, rec
    finally:
        shutil.rmtree(d, ignore_errors=True)


def local(name, side, policy='all'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(os.listdir(os.path.join(src, '.github', 'workflows')))
    res = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for f, rec in ex.map(lambda f: run_file(name, src, f, policy), wfs):
            res[f] = rec
            print(side, f, rec['exit'], rec['code'], rec['error'][:120], len(rec['legs']), 'legs', flush=True)
    json.dump(res, open(os.path.join(out(name), f'xl-{side}.json'), 'w', encoding='utf-8'), indent=1)


def wsl(name, policy='all'):
    script = '/mnt/d/Coding/lci-difftest/findings/xl_tool.py'
    cmd = f"export PATH={LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}'"
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def api(path):
    for i in range(5):
        p = subprocess.run(['gh', 'api', path], capture_output=True, text=True, encoding='utf-8')
        if p.returncode == 0:
            return json.loads(p.stdout)
        print('gh api retry', path, p.stderr[:200], flush=True)
        time.sleep(10 * (i + 1))
    raise subprocess.CalledProcessError(p.returncode, ['gh', 'api', path])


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
        if True:
            try:
                ann = [a.get('message', '')[:300] for a in api(f'repos/{REPO}/check-runs/{j["id"]}/annotations')]
            except subprocess.CalledProcessError:
                pass
        return wf, {'name': j['name'], 'id': j['id'], 'status': j['conclusion'], 'markers': mk, 'annotations': ann,
                    'warns': warns(log),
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
    json.dump(res, open(os.path.join(out(name), 'xl-gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', name, sum(len(v['legs']) for v in res.values()), 'jobs in', len(res), 'runs')


SHOWW = bool(os.environ.get('XL_SHOWW'))


def osof(name):
    n = (name or '').lower()
    return 'windows' if 'windows' in n else 'linux' if 'ubuntu' in n else '?'


def cmp(name):
    d = out(name)
    ghr = json.load(open(os.path.join(d, 'xl-gh.json'), encoding='utf-8'))
    lines = [f'# {name} (xl_tool cmp)', '']
    summary = {}
    for side in ('windows', 'linux'):
        p = os.path.join(d, f'xl-{side}.json')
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
            gl = [x for x in g['legs'] if osof(x['name']) == side]
            ll = [x for x in l['legs'] if osof(x['name']) == side]
            if not g['legs'] and l['ok'] is not False and not l['code']:
                diffs.append(f'GitHub run {g["conclusion"]} with no jobs (refused); lci exit {l["exit"]} ok')
            if g['legs'] and l['code'] and l['code'] != 'run.job_failed':
                diffs.append(f'lci error {l["code"]}: {l["error"][:200]}; GitHub run {g["conclusion"]}')
            if len(gl) != len(ll):
                diffs.append(f'leg count GitHub={len(gl)} lci={len(ll)} {[x["status"] for x in ll]} {[x.get("error") for x in ll]}')
            for a, b in zip(sorted(gl, key=lambda x: x['name']), sorted(ll, key=lambda x: x['name'])):
                st = {'failed': 'failure', 'passed': 'success'}.get(b['status'], b['status'])
                if a['status'] != st:
                    diffs.append(f'{a["name"]}: status GitHub={a["status"]} lci={b["status"]} {b.get("reason","")} {b.get("error","")[:150]}')
                wa, wb = a.get('warns', []), b.get('warns', [])
                if len(wa) != len(wb) or SHOWW:
                    diffs.append(f'{a["name"]}: warns GitHub={wa} | lci={wb} | annotations={a.get("annotations")}')
                ma, mb = a['markers'], b['markers']
                for k in sorted(set(ma) | set(mb)):
                    if ma.get(k) != mb.get(k):
                        diffs.append(f'{k}: GitHub={ma.get(k)!r} lci={mb.get(k)!r}')
            if diffs:
                lines.append(f'- **{wf}** (GitHub {g.get("url")}):')
                lines += ['  - ' + x for x in diffs]
                nd += len(diffs)
        summary[side] = nd
        if not nd:
            lines.append('- MATCH')
        lines.append('')
    open(os.path.join(d, 'xl-report.md'), 'w', encoding='utf-8').write(chr(10).join(lines))
    print(chr(10).join(lines))
    print('summary', summary)


def errs(name):
    """GitHub's error text of runs refused with no jobs (from the public run page)."""
    import html, urllib.request
    p = os.path.join(out(name), 'xl-gh.json')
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
