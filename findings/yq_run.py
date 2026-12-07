#!/usr/bin/env python3
"""YQ: run lci on clones of one fixture in odd host directories and compare with the plain clone.

Usage (Windows: python, WSL: python3):
  yq_run.py run <cases.json> <outdir> [label...]   clone + lci run per case, write <outdir>/<label>.json
  yq_run.py cmp <outdir> <base_label> [label...]    print differences against the base case
cases.json: {"src": "<local plain repo>", "url": "<origin url>", "sha": "<commit>",
             "lci_args": [...], "cases": [{"label": "x", "parent": "...", "leaf": "...",
             "branch": "fx/yq-paths", "args": ["--isolate"], "origin": "<url>", "clone": "local|copy"}]}
The work dir is parent/leaf. lci never runs unless the work dir exists and is a git repo.
"""
import json, os, shutil, subprocess, sys, time

MARK_PREFIX = 'DIFF::'
FORBIDDEN = [os.path.normcase(os.path.realpath(p)) for p in ('D:/Coding/lci', '/mnt/d/Coding/lci')]


def norm_status(s):
    s = (s or '').lower()
    return {'passed': 'success', 'ok': 'success', 'failed': 'failure'}.get(s, s)


def markers_from(text):
    out = {}
    for line in text.splitlines():
        line = line.rstrip('\r')
        if line.startswith(MARK_PREFIX) and '=' in line:
            k, v = line[len(MARK_PREFIX):].split('=', 1)
            out[k] = v
    return out


def git(*a, cwd=None, check=True):
    env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    return subprocess.run(['git'] + list(a), cwd=cwd, check=check, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', env=env)


def normalize(env):
    res = {'jobs': {}, 'gaps': [], 'skipped': []}
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if log_dir and os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['log_dir'] = log_dir
    res['gaps'] = full.get('gaps', r.get('gaps', []))
    res['skipped'] = full.get('skipped', r.get('skipped', []))
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res['jobs'][wf + '/' + (job.get('name') or job['id'])] = {
                'conclusion': norm_status(job.get('status')), 'reason': job.get('reason', ''), 'steps': [], 'markers': {}}
            continue
        for leg in legs:
            steps, marks = [], {}
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), norm_status(st.get('outcome') or st.get('conclusion') or st.get('status')),
                              st.get('reason', '')])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            res['jobs'][wf + '/' + leg.get('name', job['id'])] = {
                'conclusion': norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'error': leg.get('error', ''), 'steps': steps, 'markers': marks}
    return res


def rmtree(p):
    def _rw(func, path, _exc):
        try:
            os.chmod(path, 0o700)
            func(path)
        except OSError:
            pass
    if os.path.lexists(p):
        if os.path.islink(p):
            os.unlink(p)
        else:
            shutil.rmtree(p, onerror=_rw)


def run_case(cfg, c, outdir):
    parent = c['parent']
    work = os.path.join(parent, c['leaf']) if c.get('leaf') else parent
    out = {'label': c['label'], 'work': work, 'case': c}
    os.makedirs(parent, exist_ok=True)
    if c.get('clone', 'local') != 'reuse':
        rmtree(work)
        p = git(*c.get('git_args', []), 'clone', '-q', '--no-hardlinks', *c.get('clone_args', []), cfg['src'], work, check=False)
        if p.returncode:
            out['clone_error'] = p.stderr[-1500:]
            return out
        branch = c.get('branch', 'fx/yq-paths')
        if c.get('git_args'):
            # keep the -c settings (e.g. core.longpaths) for every later git call, lci's too
            for i in range(0, len(c['git_args']) - 1, 2):
                if c['git_args'][i] == '-c':
                    k, v = c['git_args'][i + 1].split('=', 1)
                    git(*c['git_args'], 'config', k, v, cwd=work)
        git('checkout', '-q', '-B', branch, cfg['sha'], cwd=work)
        git('remote', 'set-url', 'origin', c.get('origin', cfg['url']), cwd=work)
        git('branch', '--unset-upstream', cwd=work, check=False)
        for ref in git('for-each-ref', '--format=%(refname)', 'refs/remotes/', cwd=work).stdout.split():
            git('update-ref', '-d', ref, cwd=work)
    rw = os.path.normcase(os.path.realpath(work))
    assert os.path.isdir(os.path.join(work, '.git')), work
    assert not any(rw == f or rw.startswith(f + os.sep) for f in FORBIDDEN), work
    cwd = c.get('cwd') or work  # run from a subdir or through another spelling of the path
    lci = os.environ.get('LCI', 'lci')
    cmd = [lci, 'run', '--json'] + cfg.get('lci_args', []) + c.get('args', [])
    t0 = time.time()
    # As a shell after cd: PWD is the path as typed (Go's os.Getwd uses it when it names the same dir).
    env = dict(os.environ, PWD=os.path.abspath(cwd))
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out.update({'cmd': cmd, 'exit': p.returncode, 'seconds': round(time.time() - t0, 1), 'stderr': p.stderr[-3000:]})
    try:
        env = json.loads(p.stdout)
    except Exception:
        out['bad_json'] = p.stdout[-3000:]
        return out
    out['ok'] = env.get('ok')
    out['error'] = env.get('error')
    r = env.get('result') or {}
    out['failures'] = r.get('failures')
    out['workspace'] = r.get('workspace')
    out.update(normalize(env))
    return out


def cmd_run(cases_path, outdir, labels):
    cfg = json.load(open(cases_path, encoding='utf-8'))
    os.makedirs(outdir, exist_ok=True)
    for c in cfg['cases']:
        if labels and c['label'] not in labels:
            continue
        print('==', c['label'], flush=True)
        try:
            res = run_case(cfg, c, outdir)
        except Exception as e:  # keep going with the next path
            res = {'label': c['label'], 'exception': repr(e)}
        json.dump(res, open(os.path.join(outdir, c['label'] + '.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('   exit', res.get('exit'), 'ok', res.get('ok'), 'err', (res.get('error') or {}).get('code') if isinstance(res.get('error'), dict) else res.get('error'),
              res.get('clone_error', '')[:200], res.get('exception', ''), flush=True)


def cmp(base, other):
    diffs = []
    def key(r, k):
        v = r.get(k)
        if k == 'error' and isinstance(v, dict):
            v = (v.get('code'), v.get('message'))
        return v
    for k in ('ok', 'exit', 'error', 'clone_error', 'bad_json', 'exception'):
        if key(base, k) != key(other, k):
            diffs.append('%s: %r -> %r' % (k, key(base, k), key(other, k)))
    bj, oj = base.get('jobs', {}), other.get('jobs', {})
    for j in sorted(set(bj) | set(oj)):
        a, b = bj.get(j), oj.get(j)
        if a is None or b is None:
            diffs.append('job %s: %s -> %s' % (j, a and a['conclusion'], b and b['conclusion']))
            continue
        if a['conclusion'] != b['conclusion']:
            diffs.append('job %s conclusion: %s -> %s (%s)' % (j, a['conclusion'], b['conclusion'], b.get('error') or b.get('reason')))
        if a['steps'] != b['steps']:
            for sa, sb in zip(a['steps'], b['steps']):
                if sa != sb:
                    diffs.append('job %s step: %s -> %s' % (j, sa, sb))
            if len(a['steps']) != len(b['steps']):
                diffs.append('job %s steps: %d -> %d' % (j, len(a['steps']), len(b['steps'])))
        ma, mb = a['markers'], b['markers']
        for m in sorted(set(ma) | set(mb)):
            if ma.get(m) != mb.get(m):
                diffs.append('job %s marker %s: %r -> %r' % (j, m, ma.get(m), mb.get(m)))
    ga = sorted(json.dumps(g, sort_keys=True) for g in base.get('gaps', []))
    gb = sorted(json.dumps(g, sort_keys=True) for g in other.get('gaps', []))
    if ga != gb:
        diffs.append('gaps: %s -> %s' % (len(ga), [g for g in gb if g not in ga][:5]))
    return diffs


def cmd_cmp(outdir, base_label, labels):
    base = json.load(open(os.path.join(outdir, base_label + '.json'), encoding='utf-8'))
    if not labels:
        labels = sorted(f[:-5] for f in os.listdir(outdir) if f.endswith('.json') and f[:-5] != base_label)
    for lab in labels:
        p = os.path.join(outdir, lab + '.json')
        if not os.path.exists(p):
            continue
        other = json.load(open(p, encoding='utf-8'))
        d = cmp(base, other)
        print('##', lab, 'MATCH' if not d else '%d diffs' % len(d), '|', other.get('work', ''))
        for x in d:
            print('   ', x)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    if sys.argv[1] == 'run':
        cmd_run(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        cmd_cmp(sys.argv[2], sys.argv[3], sys.argv[4:])
