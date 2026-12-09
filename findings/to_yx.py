"""TO: copy of yx_tool with the lci MAIN build, private state and out/to-yx/<fx> (YX copy of xk_tool, --parallel 1, one file at a time): per-file lci runs, GitHub collection and compare for job-graph fuzz fixtures.

  python harness/difftest.py publish <fx>
  python findings/yx_tool.py local <fx> windows [policy] [glob]   lci per case file on this host
  python findings/yx_tool.py wsl <fx> [policy] [glob]              the same in WSL
  python findings/yx_tool.py gh <fx>                               GitHub runs of the published sha
  python findings/yx_tool.py cmp <fx>                              write out/<fx>/xk-report.md

Like xi_tool, but files that start with '_' (called workflows) stay in every local copy and
are not run on their own. Compare: markers (needs JSON parsed), job conclusions per job,
run conclusion vs lci exit code.
"""
import concurrent.futures as cf, fnmatch, json, os, re, shutil, subprocess, sys, tempfile, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_tool  # noqa: E402

ROOT = xi_tool.ROOT
marks = xi_tool.marks
def out(name):
    d = os.path.join(ROOT, 'out', 'to-yx', name)
    os.makedirs(d, exist_ok=True)
    g = os.path.join(ROOT, 'out', name, 'yx-gh.json')
    if os.path.exists(g) and not os.path.exists(os.path.join(d, 'yx-gh.json')):
        shutil.copy(g, os.path.join(d, 'yx-gh.json'))
    return d


if os.name == 'nt':
    os.environ.setdefault('LCI', os.path.join(os.environ['TEMP'], 'to-bin', 'lci.exe'))
    for _k, _s in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        os.environ.setdefault(_k, os.path.join(r'D:\to-scratch\to-state', _s))
    tempfile.tempdir = r'D:\to-scratch\yx-tmp'
    os.makedirs(tempfile.tempdir, exist_ok=True)
LINUX_PATH = xi_tool.LINUX_PATH


def run_file(name, src, f, policy):
    d = tempfile.mkdtemp(prefix='yx-')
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
        args = [os.environ.get('LCI', 'lci'), 'run', '--json', '--no-cache', '--os-policy', policy, '--parallel', '1']
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        e = j.get('error') or {}
        rec = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
               'raw': j.get('raw', ''), 'legs': [], 'jobs': []}
        r = j.get('result') or {}
        full = {}
        if r.get('log_dir') and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
            full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
        for jb in full.get('jobs', r.get('jobs', [])) or []:
            rec['jobs'].append({k: jb.get(k) for k in ('id', 'name', 'status', 'reason', 'error', 'workflow',
                                                        'conclusion', 'result')})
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


def local(name, side, policy='all', pat='*'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows'))
                 if not f.startswith('_') and fnmatch.fnmatch(f, pat))
    p = os.path.join(out(name), f'yx-{side}.json')
    res = json.load(open(p, encoding='utf-8')) if pat != '*' and os.path.exists(p) else {}
    with cf.ThreadPoolExecutor(1) as ex:
        for f, rec in ex.map(lambda f: run_file(name, src, f, policy), wfs):
            res[f] = rec
            print(side, f, rec['exit'], rec['code'], rec['error'][:120], len(rec['legs']), 'legs', flush=True)
    json.dump(res, open(p, 'w', encoding='utf-8'), indent=1)


def wsl(name, policy='all', pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/to_yx.py'
    cmd = (f"[ -x /tmp/to-bin/lci ] || {{ mkdir -p /tmp/to-bin && cp /mnt/c/Users/*/AppData/Local/Temp/to-bin/lci-linux /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }}; "
           "export LCI=/tmp/to-bin/lci LCI_STATE_DIR=/var/tmp/to-state/state LCI_TOOL_CACHE=/var/tmp/to-state/tools LCI_ACTIONS_DIR=/var/tmp/to-state/actions TMPDIR=/var/tmp; "
           f"export PATH=/tmp/to-bin:{LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' '{pat}'")
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh(name):
    xi_tool.gh(name)
    src = os.path.join(out(name), 'xi-gh.json')
    dst = os.path.join(out(name), 'yx-gh.json')
    os.replace(src, dst)
    g = json.load(open(dst, encoding='utf-8'))
    nf = len([f for f in os.listdir(os.path.join(ROOT, 'fixtures', name, '.github', 'workflows'))
              if not f.startswith('_')])
    print('runs', len(g), 'files', nf)


def norm_val(v):
    if v.startswith('{') or v.startswith('['):
        try:
            return json.dumps(json.loads(v), sort_keys=True)
        except Exception:
            return 'BADJSON:' + v
    return v


ST = {'failed': 'failure', 'passed': 'success'}


def gh_jobs(legs):
    """GitHub job names -> job key (first word; 'k / inner' -> 'k/inner') -> sorted statuses."""
    res = {}
    for lg in legs:
        n = lg['name']
        if ' / ' in n:
            a, b = n.split(' / ', 1)
            k = a.split(' ')[0] + '/' + b.split(' ')[0]
        else:
            k = n.split(' ')[0]
        res.setdefault(k, []).append(lg['status'])
    return res


def lci_jobs(legs):
    res = {}
    ids = {(lg.get('job') or '') for lg in legs}
    for lg in legs:
        k = (lg.get('job') or '').replace(' / ', '/')
        if any(i.startswith(k + '/') for i in ids):
            continue  # caller job of a reusable workflow: GitHub lists only its called jobs
        res.setdefault(k, []).append(ST.get(lg['status'], lg['status']))
    # #66: a skipped call lists every called job; GitHub lists one job named after the caller
    for c in {k.split('/')[0] for k in res if '/' in k}:
        sub = [k for k in res if k.startswith(c + '/')]
        if all(s == 'skipped' for k in sub for s in res[k]):
            for k in sub:
                del res[k]
            res[c + '?'] = ['skipped']
    return res


def collapse(sts):
    sts = sorted(sts)
    if len(sts) > 1 and all(s == 'skipped' for s in sts):
        return ['skipped']  # #39
    return sts


def run_concl(rec):
    if rec['exit'] == 0:
        return 'success'
    if rec['code'] == 'run.job_failed' or rec['exit'] == 1:
        return 'failure'
    return f'error:{rec["exit"]}:{rec["code"]}'


def cmp(name, sides='windows,linux'):
    d = out(name)
    ghr = json.load(open(os.path.join(d, 'yx-gh.json'), encoding='utf-8'))
    lines = [f'# {name} (xk_tool cmp)', '']
    summary = {}
    for side in sides.split(','):
        p = os.path.join(d, f'yx-{side}.json')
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
            gm, lm = {}, {}
            for lg in g['legs']:
                gm.update(lg['markers'])
            for lg in l['legs']:
                lm.update(lg['markers'])
            for k in sorted(set(gm) | set(lm)):
                a, b = gm.get(k), lm.get(k)
                a2, b2 = (norm_val(a) if a is not None else None), (norm_val(b) if b is not None else None)
                if a2 != b2:
                    diffs.append(f'MARK {k}: GitHub={a2} lci={b2}')
            gj, lj = gh_jobs(g['legs']), lci_jobs(l['legs'])
            for k in [k for k in lj if k.endswith('?')]:
                c = k[:-1]
                sub = [x for x in gj if x == c or x.startswith(c + '/')]
                if sub and all(s == 'skipped' for x in sub for s in gj[x]):
                    for x in sub:
                        del gj[x]
                    del lj[k]
                else:
                    lj[c + '/*'] = lj.pop(k)
            for k in sorted(set(gj) | set(lj)):
                a, b = collapse(gj.get(k, [])), collapse(lj.get(k, []))
                if a != b:
                    diffs.append(f'JOB {k}: GitHub={a} lci={b}')
            if diffs:
                lines.append(f'- **{wf}** ({g.get("url")}):')
                lines += ['  - ' + x for x in diffs]
                nd += len(diffs)
        summary[side] = nd
        if not nd:
            lines.append('- MATCH')
        lines.append('')
    open(os.path.join(d, 'yx-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))
    print('summary', summary)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp}[cmd](name, *rest)
