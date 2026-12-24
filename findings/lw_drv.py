#!/usr/bin/env python3
"""Driver of round lw. Usage: lw_drv.py local <fixture> <default|isolate|hosted|extra tag> [lci run args...] | cmp <fixture> <tag>... | gh <fixture>...
Env: LW_BASE (private folder for homes, clones, tool cache, temp), LCI (binary). KEEP=1 keeps the clone."""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as D, linux_host as H, local as L  # noqa: E402
BASE = os.path.realpath(os.environ['LW_BASE'])


def env(tag):
    h = os.path.join(BASE, 'home-' + tag)
    os.environ['DT_HOME'] = h
    e = H.clean_env()
    drop = re.compile(r'^(CLAUDE|CLAUDECODE|AI_AGENT|AWS_)|^(NPM_CONFIG_USERCONFIG|NODE_PATH|JAVA_HOME|GOPATH|GOBIN|GOCACHE|GOMODCACHE|PIP_CACHE_DIR|UV_CACHE_DIR|XDG_DATA_HOME|XDG_CONFIG_HOME|DT_HOME|LW_BASE)$')
    e = {k: v for k, v in e.items() if not drop.search(k)}
    t = os.path.join(BASE, 't')
    for d in (t, h, os.path.join(BASE, 'tc')):
        os.makedirs(d, exist_ok=True)
    e.update(HOME=h, XDG_CACHE_HOME=h + '/.cache', TMPDIR=t, LCI_TOOL_CACHE=os.path.join(BASE, 'tc'), RUSTUP_HOME=h + '/.rustup', CARGO_HOME=h + '/.cargo',
             GRADLE_USER_HOME=h + '/.gradle', LANG='C.UTF-8', JAVA_TOOL_OPTIONS=e.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + h)
    if os.environ.get('TOK'):  # a dummy value for --secret GITHUB_TOKEN
        e['GITHUB_TOKEN'] = 'dummytoken123'
    return e


def rm(p):
    if os.path.realpath(p).startswith(BASE + os.sep) and os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p, ignore_errors=True)


def local(fx, tag, args):
    os.umask(0o022)
    m = D.meta(fx)
    e = env(os.environ.get('LW_HOME', tag))
    w = os.path.join(BASE, 'w', fx + '-' + tag)
    if not os.environ.get('KEEP'):
        rm(w)
    if not os.path.isdir(w):
        subprocess.run(['git', 'clone', '-q', '--single-branch', '--no-tags', '-b', m['branch'], D.URL, w], check=True, env=e)
        subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], check=True, env=e)
        subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + m['branch']], check=True, env=e)
    t0 = time.time()
    a = {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}.get(tag.split('-')[0], [])
    if 'old' in tag:
        a = ['--isolate']
    cmd = [os.environ['LCI'], 'run', '--json', '--os-policy', 'strict', '--no-cache'] + a + args
    p = subprocess.run(cmd, cwd=w, env=e, capture_output=True, text=True, errors='replace', timeout=2400)
    try:
        j = json.loads(p.stdout)
    except ValueError:
        sys.exit('bad json ' + p.stdout[-1000:] + p.stderr[-2000:])
    res = j.get('result') or {}
    ld = res.get('log_dir') or ''
    full = json.load(open(os.path.join(ld, 'result.json'))) if ld and os.path.exists(os.path.join(ld, 'result.json')) else res
    r = {'cmd': cmd[1:], 'exit': p.returncode, 'seconds': round(time.time() - t0, 1), 'error': j.get('error'), 'gaps': full.get('gaps'),
         'annotations': full.get('annotations'), 'shimmed': full.get('shimmed'), 'jobs': {}}
    for job in full.get('jobs', []):
        for leg in job.get('legs') or [{'name': job.get('name') or job['id'], 'status': job.get('status'), 'reason': job.get('reason')}]:
            steps, marks = [], {}
            for s in leg.get('steps') or []:
                lp = os.path.join(ld, s.get('log') or '')
                text = open(lp, encoding='utf-8', errors='replace').read() if s.get('log') and os.path.isfile(lp) else ''
                marks.update(L.markers_from(text))
                steps.append({'name': s.get('name'), 'conclusion': L.norm_status(s.get('conclusion') or s.get('status')), 'reason': s.get('reason', ''),
                              'error': s.get('error', ''), 'log': text[-5000:]})
            r['jobs'][job['key'].split('/')[0] + '/' + leg.get('name', job['id'])] = {'conclusion': L.norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                                                                                      'error': leg.get('error', ''), 'steps': steps, 'markers': marks}
    json.dump(r, open(os.path.join(D.out_dir(fx), tag + '.json'), 'w'), indent=1)
    print(fx, tag, 'exit', r['exit'], r['seconds'], 's jobs', len(r['jobs']), 'err', json.dumps(r['error'])[:300], flush=True)
    if not os.environ.get('KEEP'):
        rm(w)


def ghlog(fx, g):
    p = os.path.join(D.out_dir(fx), 'gh-' + g['url'].rsplit('/', 1)[1] + '.log')
    return open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''


def cmp(fx, tag):
    g = json.load(open(os.path.join(D.out_dir(fx), 'gh.json')))
    l = json.load(open(os.path.join(D.out_dir(fx), tag + '.json')))
    if min(os.path.getmtime(os.path.join(D.out_dir(fx), n + '.json')) for n in ('gh', tag)) < D.meta(fx)['pushed']:
        sys.exit(f'{fx}: a result is older than the last push')
    print('##', fx, tag, [r['url'] for r in g['runs']], 'lci exit', l['exit'])
    nd = nm = 0
    for k in sorted(set(g['jobs']) | set(l['jobs'])):
        a, b = g['jobs'].get(k), l['jobs'].get(k)
        if not a or not b:
            print(' ', k, 'only', 'GitHub' if a else 'lci', (a or b)['conclusion'])
            continue
        out = []
        if a['conclusion'] != b['conclusion']:
            out.append(f"job GitHub={a['conclusion']} lci={b['conclusion']} {b['reason']}")
        ga = [s for s in a['steps'] if not D.SKIP_GH_STEPS.match(s[0])]
        lb = [s for s in b['steps'] if not D.SKIP_GH_STEPS.match(s['name'] or '')]
        for i in range(max(len(ga), len(lb))):
            x, y = ga[i] if i < len(ga) else None, lb[i] if i < len(lb) else None
            if not x or not y or x[1] != y['conclusion']:
                out.append(f"step {i} GitHub={x} lci={y and (y['name'], y['conclusion'], y['reason'], y['error'][:300])}")
        for mk in sorted(set(a['markers']) | set(b['markers'])):
            nm += 1
            v, w = a['markers'].get(mk), b['markers'].get(mk)
            if re.search(r'artifact-(id|url|digest)$|(primary|matched)-key$|out.commit$', mk) and v and w:
                continue
            if 'java' in fx and v and w and re.search(r'out\.(version|path)$|JAVA_HOME', mk):
                continue
            if v != w:
                out.append(f'{mk}: GitHub={v!r} lci={w!r}')
        if os.environ.get('ANN'):
            ge = [D.TS.sub('', x)[2:] for x in ghlog(fx, a).splitlines() if re.search(r'##\[(error|warning|notice)\]', x)]
            le = [x for s in b['steps'] for x in s['log'].splitlines() if re.search(r'(^|\s)(::|##\[)?(error|warning|notice)[ :\]]', x, re.I)]
            out += ['  G| ' + x[:300] for x in ge] + ['  L| ' + x[:300] for x in le]
        nd += len(out)
        if out:
            print(' ', k)
            print('\n'.join('     ' + o for o in out))
    print('  jobs', len(g['jobs']), 'markers', nm, 'diffs', nd)


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'local':
        local(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == 'cmp':
        for t in sys.argv[3:]:
            cmp(sys.argv[2], t)
    else:
        for f in sys.argv[2:]:
            {'gh': D.gh, 'publish': D.publish}[c](f)
