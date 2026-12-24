#!/usr/bin/env python3
"""MT driver (fixtures and variants: mt_gen.py). Env: DT_HOME, DIFFTEST_WORK, TMPDIR, LCI.

mt_run.py repo <name>...            builds $DIFFTEST_WORK/src-<name> (one commit per state, fixed dates)
mt_run.py pub                       disabled: publish only with harness/linux_host.py
mt_run.py gh <name>...              waits for the runs, writes out/mt-h-<name>.<i>/gh.json
mt_run.py base <name>...            each state in its own new clone, no config, --no-cache: out/.../linux.json, compared with GitHub
mt_run.py walk <name> <variant|all|pairs:SEED:N> [plain|dirty|worktree|toggle]   the history in one clone with one config
"""
import json, os, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'harness'), os.path.join(ROOT, 'findings')]
import difftest as D, linux_host as L, local as M, mt_gen as G  # noqa: E402
W = os.environ['DIFFTEST_WORK']
ID = {'GIT_AUTHOR_NAME': 'difftest', 'GIT_AUTHOR_EMAIL': 'difftest@example.invalid', 'GIT_COMMITTER_NAME': 'difftest', 'GIT_COMMITTER_EMAIL': 'difftest@example.invalid'}


def git(d, *a, env=None):
    return subprocess.run(['git', '-C', d, *a], check=True, env=env or dict(os.environ, **ID), capture_output=True, text=True).stdout.strip()


def src(n):
    return os.path.join(W, 'src-' + n)


def repo(n):
    d = src(n)
    if os.path.exists(d):
        raise SystemExit(d + ' exists')
    os.makedirs(d)
    git(d, 'init', '-q', '-b', 'fx/mt-h-' + n)
    shas = []
    for i, (lab, _) in enumerate(G.FX[n]['states'], 1):
        if i > 1:
            git(d, 'rm', '-rqf', '.')
        G.write(d, n, i)
        git(d, 'add', '-A')
        t = '2026-12-24T0%d:00:00Z' % i
        git(d, 'commit', '-qm', '%s %d %s' % (n, i, lab), env=dict(os.environ, **ID, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t))
        shas.append(git(d, 'rev-parse', 'HEAD'))
    print(n, [s[:8] for s in shas])


def shas(n):
    return git(src(n), 'rev-list', '--reverse', 'HEAD').split()


def oname(n, i):
    return 'mt-h-%s.%d' % (n, i)


def pub(n):
    raise SystemExit('disabled: publish only with harness/linux_host.py (the 66 states of mt-h-* were pushed from here, a rule slip)')


def lci(w, args, env):
    p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json'] + args, cwd=w, env=env, capture_output=True, text=True, errors='replace', timeout=400)
    try:
        e = json.loads(p.stdout)
    except Exception:
        return {'exit': p.returncode, 'error': p.stdout[-400:] + p.stderr[-400:], 'jobs': {}}
    r = e.get('result') or {}
    out = {'exit': p.returncode, 'error': None if p.returncode in (0, 1) and r else e.get('error'), 'jobs': {}, 'cached': 0, 'gaps': [], 'warn': r.get('warnings', [])}
    f = os.path.join(r.get('log_dir') or '', 'result.json')
    full = json.load(open(f)) if os.path.exists(f) else r
    out['gaps'] = [g.get('id') for g in full.get('gaps') or []]
    for j in full.get('jobs', []):
        if (j.get('reason') or '') == 'call':
            continue
        for leg in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j.get('status'), 'reason': j.get('reason'), 'steps': []}]:
            marks, fail = {}, leg.get('error') or ''
            for st in leg.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or 'x')
                t = open(lp, errors='replace').read() if os.path.isfile(lp) else ''
                marks.update(M.markers_from(t))
                if st.get('outcome') == 'failure' and not fail:
                    fail = '%s: %s' % ((st.get('name') or '')[:40], t.strip()[-200:].replace('\n', ' / '))
            out['cached'] += bool(leg.get('cached'))
            k = j['key'].split('/')[0] + '/' + (leg.get('name') or j['id'])
            out['jobs'][k] = {'conclusion': M.norm_status(leg.get('status')), 'reason': leg.get('reason') or '', 'markers': marks, 'fail': fail}
    return out


def clone(n, w):
    if os.path.exists(w):
        shutil.rmtree(w)
    env = L.clean_env()
    subprocess.run(['git', 'clone', '-q', '--no-hardlinks', src(n), w], check=True, env=env)
    b = 'fx/mt-h-' + n
    git(w, 'remote', 'set-url', 'origin', D.URL, env=env)
    git(w, 'branch', '--unset-upstream', env=env)
    git(w, 'update-ref', '-d', 'refs/remotes/origin/' + b, env=env)
    git(w, 'remote', 'set-head', 'origin', '-d', env=env)
    return env


def diffs(gh, res, marks=True):
    out = []
    if res.get('error'):
        out.append('ERROR %s' % json.dumps(res['error'])[:300])
    gj, lj = gh['jobs'], res['jobs']
    for k in sorted(set(gj) | set(lj)):
        g, l = gj.get(k), lj.get(k)
        if g is None or l is None:
            c = (g or l)['conclusion']
            if c != 'skipped' and not any(x.startswith(k + ' / ') or x.startswith(k + ' (') for x in lj):  # a caller has no row on GitHub
                out.append('%s only %s (%s)' % (k, 'GitHub' if g else 'lci', c))
            continue
        if g['conclusion'] != l['conclusion']:
            out.append('%s GitHub=%s lci=%s %s %s' % (k, g['conclusion'], l['conclusion'], l['reason'], l['fail'][:200]))
        elif marks and l['reason'] not in ('success:cached', 'success:duplicate', 'failure:duplicate'):
            for m in sorted(set(g['markers']) | set(l['markers'])):
                if m != 'leak' and g['markers'].get(m) != l['markers'].get(m):  # leak: shared work tree, documented
                    out.append('%s marker %s GitHub=%r lci=%r' % (k, m, g['markers'].get(m), l['markers'].get(m)))
    return out


def ghr(n, i):
    for f in ('gh.json', 'linux.json') if os.environ.get('MT_BASE') else ('gh.json',):  # MT_BASE=1: the clean lci run stands in
        p = os.path.join(D.out_dir(oname(n, i)), f)
        if os.path.exists(p):
            return json.load(open(p))


def base(n):
    for i, s in enumerate(shas(n), 1):
        w = os.path.join(W, 'base-' + n)
        env = clone(n, w)
        git(w, 'checkout', '-q', '-B', 'fx/mt-h-' + n, s, env=env)
        res = lci(w, ['--no-cache'], env)
        json.dump(res, open(os.path.join(D.out_dir(oname(n, i)), 'linux.json'), 'w'), indent=1)
        g = ghr(n, i)
        lab = G.FX[n]['states'][i - 1][0]
        if g:
            print(n, i, lab, 'exit', res['exit'], diffs(g, res) or 'MATCH', flush=True)
        else:
            print(n, i, lab, 'exit', res['exit'], {k: (v['conclusion'], v['markers'], v['fail'][:150]) for k, v in res['jobs'].items()}, res.get('error') or '', flush=True)
    shutil.rmtree(w)


def cfgtext(n, c):
    c = dict(c)
    if c.get('task_cache') is True:
        c['task_cache'] = G.FX[n]['tc']
        if not c['task_cache']:
            del c['task_cache']
    return json.dumps(c) + '\n'


NONE = {}  # (fixture, mode, step) -> differences without any key: the shared work tree (documented)


def walk(n, var, cfg, mode='plain'):
    """Order of states: 1..k, then 1..k again (a user who goes back), each with the leg cache on."""
    w = os.path.join(W, 'walk-%s-%s' % (n, mode))
    env, b = clone(n, w), 'fx/mt-h-' + n
    open(os.path.join(w, '.git/info/exclude'), 'a').write('.lci.yml\n')
    run = w
    if mode == 'worktree':
        run = w + '-wt'
        shutil.rmtree(run, ignore_errors=True)
        git(w, 'checkout', '-q', '--detach', env=env)
        git(w, 'worktree', 'add', '-q', '-f', run, b, env=env)
    text, bad, runs, cached = cfgtext(n, cfg), 0, 0, 0
    ss = shas(n)
    order = list(range(1, len(ss) + 1)) * (1 if n == 'cache' else 2)  # on GitHub the caches are those of the first pass
    for step, i in enumerate(order):
        args = []
        if mode == 'dirty':  # the edit is not committed: HEAD is the state before
            git(run, 'checkout', '-q', '-f', '-B', b, ss[max(i - 2, 0)], env=env)
            git(run, 'checkout', '-q', ss[i - 1], '--', '.', env=env)
            for p in git(run, 'diff', '--no-renames', '--name-only', '--diff-filter=D', ss[max(i - 2, 0)], ss[i - 1], env=env).split():
                git(run, 'rm', '-qf', '--ignore-unmatch', p, env=env)
            git(run, 'reset', '-q', env=env)
        else:
            git(run, 'checkout', '-qf', '-B', b, ss[i - 1], env=env)  # -f: a run can leave tracked changes (shared work tree)
        on = mode != 'toggle' or step % 2 == 0  # toggle: the key is there in every second run
        cf = os.path.join(run, '.lci.yml')
        if on:
            if not os.path.exists(cf) or open(cf).read() != text:  # an ignored file with a new time makes needed jobs miss
                open(cf, 'w').write(text)
        elif os.path.exists(cf):
            os.remove(cf)
        res = lci(run, args, env)
        runs += 1; cached += res.get('cached', 0)
        g = ghr(n, i)
        d = diffs(g, res) if g else ['no gh.json']
        if res['exit'] not in (0, 1):
            d.append('exit %s' % res['exit'])
        if mode == 'dirty':
            git(run, 'checkout', '-q', '-f', b, env=env)
            git(run, 'clean', '-fdq', env=env)
        if var == 'none':
            NONE[n, mode, step] = set(x.split(' ')[0] + x.split(' ')[1] for x in d)
        elif (n, mode, step) in NONE and 'isolate' not in text and 'hosted' not in text:
            d = [x for x in d if x.split(' ')[0] + x.split(' ')[1] not in NONE[n, mode, step]]
        if d:
            bad += 1
            print('  %s %s/%s run %d state %d %s: %s' % (n, var, mode, step + 1, i, G.FX[n]['states'][i - 1][0], ' | '.join(d)[:900]), flush=True)
    print('%-8s %-16s %-8s runs %d, differ %d, cached legs %d' % (n, var, mode, runs, bad, cached), flush=True)
    if mode == 'worktree':
        shutil.rmtree(run)
    shutil.rmtree(w)
    return bad


if __name__ == '__main__':
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'walk':
        mode = a[2] if len(a) > 2 else 'plain'
        for n in a[0].split(','):
            for v in a[1].split(','):
                vs = [(v, G.KEYS[v])] if v in G.KEYS else sorted(G.KEYS.items()) if v == 'all' else G.variants(int(v.split(':')[1]), int(v.split(':')[2]))
                if v != 'none' and (n, mode, 0) not in NONE:
                    vs = [('none', {})] + [x for x in vs if x[0] != 'none']
                for name, c in vs:
                    walk(n, name, c, mode)
    elif cmd == 'gh':
        for n in a:
            for i in range(1, len(shas(n)) + 1):
                D.gh(oname(n, i))
    else:
        for n in a:
            {'repo': repo, 'pub': pub, 'base': base}[cmd](n)
