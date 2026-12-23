#!/usr/bin/env python3
"""Two-commit differential runs: nb_run.py pub|gh|read|local|cmp|all <fixture>... [-m S,I,P,N]

Commit A = the fixture folder, commit B = A + "history"[0] of difftest.json ([message, {path: text or null}]).
pub: builds the two commits (fixed dates) and pushes A; gh: waits for A, pushes B, waits for B, stores out/<fx>/gh-{A,B}.json.
local: one clone per mode, runs A, B, B again. Modes: S shared, I --isolate, P --isolate --parallel 4 with the leg
cache on, N --isolate with LCI_SLOTS=0, Q = P with LCI_SLOTS=0. All with --actions-cache persist. cmp: out/<fx>/report.md. Env: DT_HOME, DIFFTEST_WORK, LCI.
"""
import collections, concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, threading, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
assert os.environ.get('DT_HOME') and os.environ.get('DIFFTEST_WORK'), 'set DT_HOME and DIFFTEST_WORK'
import difftest as D, linux_host as L, local as M  # noqa: E402
MODES = {'S': ['--isolate=false', '--no-cache'], 'I': ['--isolate', '--no-cache'], 'P': ['--isolate', '--parallel', '4'], 'N': ['--isolate', '--no-cache'], 'Q': ['--isolate', '--parallel', '4']}
LOCK = threading.Lock()
EXTRA = re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))')


def ident(i):
    d = '2026-12-01T10:0%d:00Z' % i
    return dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid', GIT_AUTHOR_DATE=d,
                GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid', GIT_COMMITTER_DATE=d)


def build(n, t):
    c = D.cfg(n); src = os.path.join(ROOT, 'fixtures', n)
    g = lambda *a, i=0: subprocess.run(['git', '-C', t, *a], check=True, env=ident(i), capture_output=True, text=True).stdout.strip()
    shutil.copytree(src, t, dirs_exist_ok=True, symlinks=True)
    g('init', '-q', '-b', 'fx/' + n); g('config', 'core.autocrlf', 'false'); g('add', '-A')
    for f in c.get('exec', []):
        g('update-index', '--chmod=+x', f); os.chmod(os.path.join(t, f), 0o755)
    g('commit', '-qm', c.get('message', 'feat: first version of ' + n)); shas = [g('rev-parse', 'HEAD')]
    for i, (msg, files) in enumerate(c.get('history', [])):
        for p, text in files.items():
            q = os.path.join(t, p)
            if text is None:
                os.remove(q); continue
            os.makedirs(os.path.dirname(q), exist_ok=True)
            if isinstance(text, list):  # [old, new] replaces text
                s = open(q, newline='').read(); assert text[0] in s, (p, text); text = s.replace(text[0], text[1])
            open(q, 'w', newline='').write(text)
        g('add', '-A', i=i + 1); g('commit', '-qm', msg, i=i + 1); shas.append(g('rev-parse', 'HEAD'))
    return shas


def push(t, n, sha):
    subprocess.run(['git', '-C', t, 'push', '-q', '--force', D.URL, sha + ':refs/heads/fx/' + n], check=True)


def pub(n):
    t = tempfile.mkdtemp(prefix='nb-'); shas = build(n, t); push(t, n, shas[0]); shutil.rmtree(t)
    json.dump({'name': n, 'branch': 'fx/' + n, 'shas': shas, 'pushed': time.time()}, open(D.out_dir(n) + '/nbmeta.json', 'w'))
    print('pushed A', n, shas[0][:8], flush=True)


def meta(n): return json.load(open(D.out_dir(n) + '/nbmeta.json'))


def ghwait(n, sha, lab, t0):
    d = D.out_dir(n); json.dump({'name': n, 'branch': 'fx/' + n, 'sha': sha, 'pushed': t0}, open(d + '/meta.json', 'w'))
    D.gh(n); r = json.load(open(d + '/gh.json'))
    for run in r['runs']:
        run['artifacts'] = sorted(a['name'] for a in D.api('repos/%s/actions/runs/%s/artifacts?per_page=100' % (D.REPO, run['id']))['artifacts'])
    for j in r['jobs'].values():
        j['ann'] = [] if j['conclusion'] == 'skipped' else sorted([{'failure':'error'}.get(a['annotation_level'], a['annotation_level']), a['title'] or '', a['message'], a['path'] if a['path'] != '.github' else '', a['start_line'] if a['path'] != '.github' else 0]
                    for a in D.api('repos/%s/check-runs/%s/annotations?per_page=100' % (D.REPO, j['url'].split('/')[-1])) if not EXTRA.match(a['message']))
    json.dump(r, open(d + '/gh-%s.json' % lab, 'w'), indent=1)


def gh(n):
    m = meta(n); ghwait(n, m['shas'][0], 'A', m['pushed'])
    if len(m['shas']) > 1:
        t = tempfile.mkdtemp(prefix='nb-'); shas = build(n, t)
        assert shas == m['shas'], 'fixture changed after pub'
        push(t, n, shas[1]); shutil.rmtree(t); ghwait(n, shas[1], 'B', time.time())


def read(n):  # reads finished runs again, pushes nothing
    for lab, sha in zip('AB', meta(n)['shas']):
        ghwait(n, sha, lab, 0)


def norm(full, log_dir):
    jobs = {}
    for job in full.get('jobs', []):
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or [{'name': job.get('name') or job['id'], 'status': job.get('status'), 'reason': job.get('reason'), 'steps': []}]:
            steps, marks, codes, anns = [], {}, [], list(leg.get('annotations') or [])
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), M.norm_status(st.get('conclusion') or st.get('status')), st.get('reason', '')])
                anns += st.get('annotations') or []
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                    codes.append(st['exit_code'])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(M.markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            jobs[wf + '/' + leg.get('name', job['id'])] = {'conclusion': M.norm_status(leg.get('status')), 'reason': leg.get('reason', ''), 'error': leg.get('error', ''),
                                                          'cached': leg.get('cached_from'), 'steps': steps, 'markers': marks, 'exit_codes': codes, 'log_dir': log_dir}
    return jobs


def local(n, mode):
    m, c = meta(n), D.cfg(n)
    with LOCK:  # clean_env writes the private .gitconfig
        env = L.clean_env()
    env['JAVA_TOOL_OPTIONS'] = env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + env['HOME']  # the JVM reads the home from passwd
    env['XDG_STATE_HOME'] = os.path.join(env['HOME'], 'state')
    if mode in 'NQ': env['LCI_SLOTS'] = '0'
    env.update(c.get('env', {}))
    w = os.path.join(env['DIFFTEST_WORK'], mode, n); shutil.rmtree(w, ignore_errors=True); os.makedirs(os.path.dirname(w), exist_ok=True)
    t = tempfile.mkdtemp(prefix='nb-'); assert build(n, t) == m['shas'], 'fixture changed after pub'
    g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
    subprocess.run(['git', 'clone', '-q', t, w], check=True, env=env); shutil.rmtree(t)
    g('remote', 'set-url', 'origin', D.URL)
    g('fetch', '-q', '--no-tags', 'origin', '+refs/heads/main:refs/remotes/origin/main', 'main'); g('remote', 'set-head', 'origin', 'main')
    b = m['branch']; g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/' + b)
    for i, k in [(i, k) for i in range(len(m['shas'])) for k in ('1' if i == 0 and len(m['shas']) > 1 else '12')]:
        sha = m['shas'][i]
        if k == '1':
            g('checkout', '-q', '-f', '-B', b, sha)
            if mode == 'S': g('clean', '-ffdxq')
            if i: g('update-ref', 'refs/remotes/origin/' + b, m['shas'][0]); g('branch', '-q', '--set-upstream-to=origin/' + b)
        if 1:
            cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--actions-cache', 'persist', *MODES[mode], *c.get('lci_args', [])]
            t0 = time.time(); lab = '%s-%s%s' % (mode, 'AB'[i], k)
            try:
                p = subprocess.run(cmd, cwd=w, env=env, capture_output=True, text=True, errors='replace', timeout=900)
            except subprocess.TimeoutExpired:
                print(n, lab, 'TIMEOUT', flush=True); continue
            res = {'exit': p.returncode, 'secs': round(time.time() - t0), 'work': w, 'jobs': {}, 'raw': p.stdout[-6000:], 'err': p.stderr[-1500:]}
            try:
                e = json.loads(p.stdout); ld = e['result']['log_dir']; full = json.load(open(ld + '/result.json'))
                res.update(error=e.get('error'), jobs=norm(full, ld), gaps=full.get('gaps', []), ann=[[a.get('level'), a.get('title') or '', a.get('message'), a.get('path') or a.get('file') or '', a.get('line') or a.get('start_line') or 0, a.get('job') or a.get('leg')] for a in full.get('annotations') or []],
                           artifacts=sorted(a.get('name') for a in full.get('artifacts') or []), failures=e['result'].get('failures'), dir=ld)
            except Exception as x:
                res['error'] = 'bad json %r' % x
            json.dump(res, open(D.out_dir(n) + '/lci-%s.json' % lab, 'w'), indent=1)
            print(n, lab, 'exit', p.returncode, res['secs'], 's', flush=True)


SK = re.compile(r'^(Set up job|Complete job|Post .*|Set up runner|Initialize containers|Stop containers)$')


def cmp(n):
    d = D.out_dir(n); ign = [re.compile(x) for x in D.cfg(n).get('ignore_markers', [])]; out = ['# ' + n]; seen = collections.OrderedDict()
    for c in 'AB':
        if not os.path.exists(d + '/gh-%s.json' % c): continue
        G = json.load(open(d + '/gh-%s.json' % c)); out.append('%s: %s' % (c, ' '.join(r['url'] + ' ' + str(r['conclusion']) for r in G['runs'])))
        for mode in 'SIPNQ':
            for k in '12':
                f = d + '/lci-%s-%s%s.json' % (mode, c, k)
                if not os.path.exists(f): continue
                R = json.load(open(f)); lab = mode + '-' + c + k; df = []
                if R.get('error') and not (isinstance(R['error'], dict) and R['error'].get('code') == 'run.job_failed'): df.append('lci error ' + json.dumps(R['error'])[:300])
                for j in sorted(set(G['jobs']) | set(R['jobs'])):
                    a, b = G['jobs'].get(j), R['jobs'].get(j)
                    if not a or not b: df.append('`%s` only %s (%s)' % (j, 'GitHub' if a else 'lci', (a or b)['conclusion'])); continue
                    if a['conclusion'] != b['conclusion']: df.append('`%s` conclusion GH=%s lci=%s %s %s' % (j, a['conclusion'], b['conclusion'], b.get('reason'), b.get('error')))
                    if b.get('cached') or (b['reason'] or '').startswith('cache'): continue
                    sa = [s for s in a['steps'] if not SK.match(s[0])]; sb = [s[:2] for s in b['steps'] if not SK.match(s[0] or '')]
                    if sa != sb: df.append('`%s` steps GH-only %s lci-only %s' % (j, [s for s in sa if s not in sb], [s for s in sb if s not in sa]))
                    if a['exit_codes'] != b['exit_codes']: df.append('`%s` codes GH=%s lci=%s' % (j, a['exit_codes'], b['exit_codes']))
                    for q in sorted(set(a['markers']) | set(b['markers'])):
                        x, y = a['markers'].get(q), b['markers'].get(q)
                        if x != y and not any(i.search(q) for i in ign): df.append('`%s` %s: GH=%r lci=%r' % (j, q, x, y))
                ga = collections.Counter(json.dumps(x[:5]) for j in G['jobs'].values() for x in j['ann']); la = collections.Counter(json.dumps([x[0], x[1], x[2], x[3], x[4] if x[3] else 0]) for x in R.get('ann', []) if not EXTRA.match(x[2] or ''))
                if not any(j.get('cached') for j in R['jobs'].values()):
                    df += ['ann GH-only ' + x[:260] for x in (ga - la)] + ['ann lci-only ' + x[:260] for x in (la - ga)]
                for x in df: seen.setdefault(c + ' ' + x, []).append(mode + k)
                if not df: seen.setdefault(c + ' MATCH', []).append(mode + k)
                if R.get('gaps'): seen.setdefault(c + ' gaps ' + json.dumps(R['gaps'])[:300], []).append(mode + k)
    out += ['- [%s] %s' % (','.join(v), k if len(k) < 700 else k[:700] + '...') for k, v in seen.items() if v[0][0] != 'S' or len(v) > 3 or any(x[0] != 'S' for x in v)] + ['## only in S'] + ['- [%s] %s' % (','.join(v), k[:300]) for k, v in seen.items() if all(x[0] == 'S' for x in v)]
    open(d + '/report.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; modes = 'SIP'
    if '-m' in a: i = a.index('-m'); modes = a[i + 1].replace(',', ''); del a[i:i + 2]
    cmd, names = a[0], a[1:]
    if cmd in ('pub', 'all'): [pub(n) for n in names]
    with cf.ThreadPoolExecutor(8) as ex:
        fs = []
        if cmd == 'read': fs += [ex.submit(read, n) for n in names]
        if cmd in ('gh', 'all'): fs += [ex.submit(gh, n) for n in names]
        if cmd in ('local', 'all'): fs += [ex.submit(lambda n=n: [local(n, m) for m in modes]) for n in names]
        for f in fs:
            try: f.result()
            except Exception as e: print('ERROR', repr(e), getattr(e, 'stderr', ''), flush=True)
    if cmd != 'pub': [cmp(n) for n in names]
